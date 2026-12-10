"""
DORA Art. 28/31 ICT Provider & Live GLEIF Level-1/Level-2 LEI Validator.
Data source: https://api.gleif.org/api/v1 (CC0 1.0 Universal Open Data, no API key required).
"""

from __future__ import annotations

import asyncio
import os
import re
import threading
import time
from typing import Any, Dict, Optional

import httpx

DEFAULT_GLEIF_API_BASE = "https://api.gleif.org/api/v1"
MAX_CACHE_ENTRIES = 512

GLEIF_LOU_PREFIXES: Dict[str, str] = {
    "3912": "WM Datenservice (Germany)",
    "5299": "WM Datenservice (Germany)",
    "9695": "INSEE (France)",
    "5493": "DTCC / GMEI Utility (Global)",
    "2138": "London Stock Exchange (UK)",
    "7245": "Kamer van Koophandel (Netherlands)",
    "8156": "InfoCamere (Italy)",
    "9598": "Registradores de Espana (Spain)",
    "5067": "Oesterreichische Kontrollbank (Austria)",
}

DORA_ICT_SERVICE_CATEGORIES: Dict[str, str] = {
    "S01": "ICT project management",
    "S02": "ICT Development / Software engineering",
    "S03": "ICT Help desk and first level support",
    "S04": "ICT security management services (SOC / SIEM)",
    "S05": "Provision of data (Market & Reference Data Feeds)",
    "S06": "Data analysis and business intelligence",
    "S07": "ICT, facilities and hosting services (excluding Cloud)",
    "S08": "Computation (Cloud IaaS / PaaS / Compute)",
    "S09": "Non-Cloud Data storage",
    "S10": "Telecom carrier",
    "S11": "Network infrastructure",
    "S12": "Hardware and physical devices",
    "S13": "Software licensing (excluding SaaS)",
    "S14": "ICT operation management (including maintenance)",
    "S15": "ICT Consulting",
    "S16": "ICT Risk management",
    "S17": "Cloud services: IaaS",
    "S18": "Cloud services: PaaS",
    "S19": "Cloud services: SaaS",
}

EU_EEA_COUNTRIES = {
    "AT", "BE", "BG", "CY", "CZ", "DE", "DK", "EE", "ES", "FI", "FR", "GR",
    "HR", "HU", "IE", "IS", "IT", "LI", "LT", "LU", "LV", "MT", "NL", "NO",
    "PL", "PT", "RO", "SE", "SI", "SK",
}

CTPP_KEYWORDS = (
    "AMAZON", "AWS", "MICROSOFT", "AZURE", "GOOGLE", "ALPHABET",
    "ORACLE", "IBM", "SAP", "SALESFORCE", "CLOUDFLARE",
)

_CACHE_LOCK = threading.Lock()
_GLEIF_CACHE: Dict[str, tuple[float, Dict[str, Any]]] = {}


def verify_iso17442_lei_mod97(lei: str) -> bool:
    """Deterministic ISO 17442 / ISO 7064 Mod 97-10 check digit validation."""
    cleaned = lei.strip().upper()
    if not re.fullmatch(r"[A-Z0-9]{18}[0-9]{2}", cleaned):
        return False
    numeric = [ch if ch.isdigit() else str(ord(ch) - 55) for ch in cleaned]
    return int("".join(numeric)) % 97 == 1


def _cache_get(lei: str) -> Optional[Dict[str, Any]]:
    now = time.monotonic()
    with _CACHE_LOCK:
        entry = _GLEIF_CACHE.get(lei)
        if not entry:
            return None
        expires_at, payload = entry
        if now >= expires_at:
            _GLEIF_CACHE.pop(lei, None)
            return None
        out = dict(payload)
        out["cacheHit"] = True
        return out


def _cache_set(lei: str, payload: Dict[str, Any], ttl: float) -> None:
    if ttl <= 0:
        return
    with _CACHE_LOCK:
        if len(_GLEIF_CACHE) >= MAX_CACHE_ENTRIES and lei not in _GLEIF_CACHE:
            _GLEIF_CACHE.pop(next(iter(_GLEIF_CACHE)), None)
        stored = dict(payload)
        stored["cacheHit"] = False
        _GLEIF_CACHE[lei] = (time.monotonic() + ttl, stored)


def _extract_parent(payload: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    data = payload.get("data")
    if not isinstance(data, dict):
        return None
    attrs = data.get("attributes") or {}
    entity = attrs.get("entity") or {}
    reg = attrs.get("registration") or {}
    return {
        "lei": attrs.get("lei") or data.get("id"),
        "legalName": (entity.get("legalName") or {}).get("name"),
        "entityStatus": entity.get("status"),
        "registrationStatus": reg.get("status"),
        "jurisdiction": entity.get("jurisdiction"),
        "legalCountry": (entity.get("legalAddress") or {}).get("country"),
    }


async def _fetch_parent(client: httpx.AsyncClient, url: str, timeout: float) -> Optional[Dict[str, Any]]:
    try:
        resp = await client.get(url, timeout=timeout)
        return _extract_parent(resp.json()) if resp.status_code == 200 else None
    except Exception:
        return None


async def fetch_gleif_record(lei: str) -> Dict[str, Any]:
    """Fetch Level-1 entity metadata and Level-2 parent chain from api.gleif.org."""
    normalized = lei.strip().upper()
    if os.getenv("GLEIF_LIVE_LOOKUP_ENABLED", "true").strip().lower() in ("0", "false", "no", "off"):
        return {"lookupStatus": "DISABLED", "found": None, "leiRegistryActive": None, "source": "api.gleif.org", "cacheHit": False}

    cached = _cache_get(normalized)
    if cached is not None:
        return cached

    base_url = os.getenv("GLEIF_API_BASE_URL", DEFAULT_GLEIF_API_BASE).rstrip("/")
    headers = {"Accept": "application/vnd.api+json", "User-Agent": "iotpay-mcp-oss/1.0 (+https://iotpay.eu)"}

    try:
        async with httpx.AsyncClient(headers=headers, follow_redirects=True) as client:
            resp = await client.get(f"{base_url}/lei-records/{normalized}", timeout=4.0)
            if resp.status_code == 404:
                res = {"lookupStatus": "NOT_FOUND", "found": False, "leiRegistryActive": False, "source": "api.gleif.org", "license": "CC0-1.0", "cacheHit": False}
                _cache_set(normalized, res, 300.0)
                return res
            if resp.status_code != 200:
                return {"lookupStatus": "UNAVAILABLE_FALLBACK", "found": None, "leiRegistryActive": None, "source": "api.gleif.org", "fallbackReason": f"HTTP {resp.status_code}", "cacheHit": False}

            body = resp.json()
            data = body.get("data") or {}
            attrs = data.get("attributes") or {}
            entity = attrs.get("entity") or {}
            reg = attrs.get("registration") or {}
            rels = data.get("relationships") or {}

            direct_links = (rels.get("direct-parent") or {}).get("links") or {}
            ultimate_links = (rels.get("ultimate-parent") or {}).get("links") or {}
            direct_url = direct_links.get("lei-record")
            ultimate_url = ultimate_links.get("lei-record")

            direct_parent = None
            ultimate_parent = None
            tasks, keys = [], []
            if direct_url:
                tasks.append(_fetch_parent(client, direct_url, 2.5))
                keys.append("direct")
            if ultimate_url:
                tasks.append(_fetch_parent(client, ultimate_url, 2.5))
                keys.append("ultimate")
            if tasks:
                for key, val in zip(keys, await asyncio.gather(*tasks, return_exceptions=True)):
                    if isinstance(val, dict):
                        if key == "direct":
                            direct_parent = val
                        else:
                            ultimate_parent = val

            entity_status = entity.get("status")
            reg_status = reg.get("status")
            res = {
                "lookupStatus": "FOUND",
                "found": True,
                "leiRegistryActive": bool(entity_status == "ACTIVE" and reg_status == "ISSUED"),
                "source": "api.gleif.org",
                "license": "CC0-1.0",
                "goldenCopyPublishDate": ((body.get("meta") or {}).get("goldenCopy") or {}).get("publishDate"),
                "legalName": (entity.get("legalName") or {}).get("name"),
                "entityStatus": entity_status,
                "registrationStatus": reg_status,
                "conformityFlag": attrs.get("conformityFlag"),
                "jurisdiction": entity.get("jurisdiction"),
                "legalCountry": (entity.get("legalAddress") or {}).get("country"),
                "nextRenewalDate": reg.get("nextRenewalDate"),
                "parentChain": {
                    "directParent": direct_parent,
                    "directParentReportingException": bool(not direct_url and direct_links.get("reporting-exception")),
                    "ultimateParent": ultimate_parent,
                    "ultimateParentReportingException": bool(not ultimate_url and ultimate_links.get("reporting-exception")),
                },
                "cacheHit": False,
            }
            _cache_set(normalized, res, 3600.0)
            return res
    except Exception as exc:
        return {"lookupStatus": "UNAVAILABLE_FALLBACK", "found": None, "leiRegistryActive": None, "source": "api.gleif.org", "fallbackReason": type(exc).__name__, "cacheHit": False}


async def validate_dora_ict_provider_logic(
    provider_lei: str,
    provider_name: Optional[str] = None,
    euid: Optional[str] = None,
    ict_service_code: str = "S01",
    supports_critical_function: bool = True,
    country_code: str = "DE",
) -> Dict[str, Any]:
    """Validate DORA Art. 28/31 ICT provider LEI, live GLEIF Level-1/2 status, EUID & Annex III taxonomy."""
    lei = str(provider_lei or "").strip().upper()
    name = str(provider_name or "").strip()
    euid_clean = str(euid or "").strip().upper()
    svc_code = str(ict_service_code or "S01").strip().upper()
    cc = str(country_code or "DE").strip().upper()

    lei_format_ok = bool(re.fullmatch(r"[A-Z0-9]{18}[0-9]{2}", lei))
    lei_mod97_ok = verify_iso17442_lei_mod97(lei) if lei_format_ok else False
    lou_prefix = lei[:4] if len(lei) >= 4 else ""
    euid_valid = bool(re.fullmatch(r"[A-Z]{2}[A-Z0-9.]{4,28}", euid_clean)) if euid_clean else True
    svc_valid = svc_code in DORA_ICT_SERVICE_CATEGORIES

    gleif = await fetch_gleif_record(lei) if lei_mod97_ok else {
        "lookupStatus": "SKIPPED_INVALID_LEI",
        "found": False,
        "leiRegistryActive": False,
        "source": "api.gleif.org",
        "cacheHit": False,
    }
    lookup_status = gleif.get("lookupStatus", "UNAVAILABLE_FALLBACK")
    mode = (
        "LIVE_GLEIF_REGISTRY" if lookup_status in ("FOUND", "NOT_FOUND")
        else ("SYNTAX_REJECTED" if lookup_status == "SKIPPED_INVALID_LEI" else "OFFLINE_MOD97_FALLBACK")
    )

    gleif_cc = (gleif.get("legalCountry") or gleif.get("jurisdiction") or "").strip().upper()[:2]
    effective_cc = gleif_cc or cc
    parent_chain = gleif.get("parentChain") or {}
    direct_parent = parent_chain.get("directParent") or {}
    ultimate_parent = parent_chain.get("ultimateParent") or {}
    ult_cc = (ultimate_parent.get("legalCountry") or ultimate_parent.get("jurisdiction") or "").strip().upper()[:2]

    candidate_names = [name, str(gleif.get("legalName") or ""), str(direct_parent.get("legalName") or ""), str(ultimate_parent.get("legalName") or "")]
    is_ctpp = any(k in n.upper() for n in candidate_names if n for k in CTPP_KEYWORDS)

    if lookup_status == "FOUND":
        is_roi_ready = bool(lei_mod97_ok and gleif.get("leiRegistryActive") is True and euid_valid and svc_valid)
    elif lookup_status == "NOT_FOUND":
        is_roi_ready = False
    else:
        is_roi_ready = bool(lei_mod97_ok and euid_valid and svc_valid)

    return {
        "regulationStandard": "DORA Regulation (EU) 2022/2554 Art. 28(3) & ITS (EU) 2024/2956",
        "verificationMode": mode,
        "isRoIReady": is_roi_ready,
        "leiValidation": {
            "format20CharValid": lei_format_ok,
            "iso17442Mod97CheckValid": lei_mod97_ok,
            "louPrefix": lou_prefix,
            "issuingLou": GLEIF_LOU_PREFIXES.get(lou_prefix, "Accredited GLEIF Local Operating Unit"),
            "gleifLookupStatus": lookup_status,
            "gleifRegistryActive": gleif.get("leiRegistryActive"),
        },
        "gleifRegistry": gleif,
        "euidValidation": {"provided": bool(euid_clean), "syntaxValid": euid_valid},
        "doraTaxonomyAndRisk": {
            "ictServiceCode": svc_code,
            "ictServiceCategory": DORA_ICT_SERVICE_CATEGORIES.get(svc_code, "General ICT Third-Party Service"),
            "taxonomyCodeValid": svc_valid,
            "supportsCriticalOrImportantFunction": bool(supports_critical_function),
            "euEeaJurisdiction": effective_cc in EU_EEA_COUNTRIES,
            "countryCode": effective_cc,
            "ultimateParentOutsideEuEea": bool(ult_cc and ult_cc not in EU_EEA_COUNTRIES),
            "esaCtppConcentrationWatchlist": is_ctpp,
            "requiredRoiTemplates": ["B_02.01", "B_02.02", "B_05.01", "B_05.02"],
        },
        "disclaimer": "Non-binding open-source technical register check (MIT, AS IS). For signed Ed25519 Verifiable Credentials, EU sanctions screening & EN 16931 validation, see https://iotpay.eu.",
    }
