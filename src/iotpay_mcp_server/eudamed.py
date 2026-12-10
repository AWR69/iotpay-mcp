"""
EUDAMED MDR/IVDR UDI-DI & Live EU Commission DG SANTE Actors Data Lake Validator.
Data source: https://api.datalake.sante.service.ec.europa.eu/eudamed/actors (api-version=v1.0, Open Access).
Zero-PII: strips all personal contact/PRRC fields before returning or caching.
"""

from __future__ import annotations

import os
import re
import threading
import time
from typing import Any, Dict, Optional

import httpx

DEFAULT_EUDAMED_API_BASE = "https://api.datalake.sante.service.ec.europa.eu/eudamed"
MAX_CACHE_ENTRIES = 512

EUDAMED_ACTOR_ROLES: Dict[str, str] = {
    "MF": "Manufacturer",
    "AR": "Authorised Representative",
    "PR": "System/Procedure Pack Producer",
    "IM": "Importer",
}

EMDN_CATEGORY_MAP: Dict[str, str] = {
    "A": "Devices for administration, withdrawal and collection",
    "C": "Cardiovascular devices",
    "F": "Dialysis devices",
    "G": "Gastrointestinal devices",
    "J": "Active implantable devices",
    "M": "General and specialist dressings",
    "N": "Nervous and medullary systems devices",
    "P": "Implantable prosthetic devices and osteosynthesis",
    "Q": "Dental, ophthalmologic and ENT devices",
    "R": "Respiratory and anaesthesia devices",
    "S": "Sterilisation devices",
    "T": "Patient protective equipment and incontinence aids",
    "U": "Urogenital system devices",
    "V": "Various medical devices",
    "W": "In vitro diagnostic medical devices (IVD)",
    "Y": "Devices for persons with disabilities",
    "Z": "Medical equipment and standalone medical software (SaMD)",
}

_CACHE_LOCK = threading.Lock()
_ACTOR_CACHE: Dict[str, tuple[float, Dict[str, Any]]] = {}


def verify_gs1_gtin_check_digit(gtin: str) -> bool:
    """Deterministic GS1 GTIN-8/12/13/14 Modulo-10 check digit verification."""
    digits = re.sub(r"[^0-9]", "", gtin)
    if len(digits) not in (8, 12, 13, 14):
        return False
    body, expected = digits[:-1], int(digits[-1])
    total = sum(int(ch) * (3 if idx % 2 == 0 else 1) for idx, ch in enumerate(reversed(body)))
    return ((10 - (total % 10)) % 10) == expected


def _cache_get(srn: str) -> Optional[Dict[str, Any]]:
    now = time.monotonic()
    with _CACHE_LOCK:
        entry = _ACTOR_CACHE.get(srn)
        if not entry:
            return None
        expires_at, payload = entry
        if now >= expires_at:
            _ACTOR_CACHE.pop(srn, None)
            return None
        out = dict(payload)
        out["cacheHit"] = True
        return out


def _cache_set(srn: str, payload: Dict[str, Any], ttl: float) -> None:
    if ttl <= 0:
        return
    with _CACHE_LOCK:
        if len(_ACTOR_CACHE) >= MAX_CACHE_ENTRIES and srn not in _ACTOR_CACHE:
            _ACTOR_CACHE.pop(next(iter(_ACTOR_CACHE)), None)
        stored = dict(payload)
        stored["cacheHit"] = False
        _ACTOR_CACHE[srn] = (time.monotonic() + ttl, stored)


async def fetch_eudamed_actor(actor_srn: str) -> Dict[str, Any]:
    """Query official EU Commission DG SANTE EUDAMED Public Actors API (Zero-PII)."""
    srn = actor_srn.strip().upper()
    if os.getenv("EUDAMED_LIVE_LOOKUP_ENABLED", "true").strip().lower() in ("0", "false", "no", "off"):
        return {"lookupStatus": "DISABLED", "found": None, "actorActive": None, "source": "api.datalake.sante.service.ec.europa.eu", "cacheHit": False}

    cached = _cache_get(srn)
    if cached is not None:
        return cached

    base_url = os.getenv("EUDAMED_API_BASE_URL", DEFAULT_EUDAMED_API_BASE).rstrip("/")
    headers = {"Accept": "application/json", "User-Agent": "iotpay-mcp-oss/1.0 (+https://iotpay.eu)"}

    try:
        async with httpx.AsyncClient(headers=headers, follow_redirects=True) as client:
            resp = await client.get(
                f"{base_url}/actors",
                params={"ACTOR_ID": srn, "format": "json", "api-version": "v1.0"},
                timeout=5.0,
            )
            if resp.status_code != 200:
                return {"lookupStatus": "UNAVAILABLE_FALLBACK", "found": None, "actorActive": None, "source": "api.datalake.sante.service.ec.europa.eu", "fallbackReason": f"HTTP {resp.status_code}", "cacheHit": False}

            values = resp.json().get("value")
            if not isinstance(values, list) or not values:
                res = {"lookupStatus": "NOT_FOUND", "found": False, "actorActive": False, "source": "api.datalake.sante.service.ec.europa.eu", "apiVersion": "v1.0", "cacheHit": False}
                _cache_set(srn, res, 300.0)
                return res

            rec = next((r for r in values if isinstance(r, dict) and str(r.get("ACTOR_ID") or "").upper() == srn), values[0])
            status_str = str(rec.get("STATUS") or "").strip()
            res = {
                "lookupStatus": "FOUND",
                "found": True,
                "actorActive": status_str.lower() == "active",
                "source": "api.datalake.sante.service.ec.europa.eu",
                "apiVersion": "v1.0",
                "actorId": rec.get("ACTOR_ID"),
                "name": rec.get("NAME"),
                "abbreviatedName": rec.get("ABBREVIATED_NAME"),
                "status": status_str,
                "actorType": rec.get("ACTOR_TYPE"),
                "countryCode": rec.get("ACT_COUNTRY_ISO2_CODE"),
                "countryName": rec.get("ACT_COUNTRY_NAME"),
                "countryType": rec.get("ACT_COUNTRY_TYPE"),
                "version": int(rec["VERSION"]) if isinstance(rec.get("VERSION"), (int, float)) else rec.get("VERSION"),
                "cacheHit": False,
            }
            _cache_set(srn, res, 3600.0)
            return res
    except Exception as exc:
        return {"lookupStatus": "UNAVAILABLE_FALLBACK", "found": None, "actorActive": None, "source": "api.datalake.sante.service.ec.europa.eu", "fallbackReason": type(exc).__name__, "cacheHit": False}


async def verify_eudamed_udi_device_logic(
    udi_di: str,
    actor_srn: Optional[str] = None,
    emdn_code: Optional[str] = None,
    regulation: str = "MDR",
    risk_class: str = "IIa",
    notified_body_code: Optional[str] = None,
) -> Dict[str, Any]:
    """Validate EU MDR/IVDR UDI-DI syntax, live EU SANTE EUDAMED Actor SRN, EMDN & Notified Body code."""
    udi = str(udi_di or "").strip()
    srn = str(actor_srn or "").strip().upper()
    emdn = str(emdn_code or "").strip().upper()
    reg = str(regulation or "MDR").strip().upper()
    rclass = str(risk_class or "IIa").strip()
    nb = str(notified_body_code or "").strip()

    clean_digits = re.sub(r"[^0-9]", "", udi)
    if udi.isdigit() and len(udi) in (8, 12, 13, 14):
        agency, udi_ok = "GS1 (GTIN)", verify_gs1_gtin_check_digit(udi)
    elif udi.startswith("+") and len(udi) >= 7:
        agency, udi_ok = "HIBCC (HIBC)", True
    elif udi.startswith("=") and len(udi) >= 10:
        agency, udi_ok = "ICCBBA (ISBT 128)", True
    elif len(clean_digits) in (13, 14) and verify_gs1_gtin_check_digit(clean_digits):
        agency, udi_ok = "GS1 (Formatted GTIN)", True
    elif re.fullmatch(r"[A-Z0-9]{10,25}", udi.upper()):
        agency, udi_ok = "Basic UDI-DI (GMN)", True
    else:
        agency, udi_ok = "UNKNOWN", False

    srn_match = re.fullmatch(r"([A-Z]{2})-(MF|AR|PR|IM)-([0-9]{9})", srn) if srn else None
    srn_valid = bool(srn_match) if srn else True
    srn_role = EUDAMED_ACTOR_ROLES.get(srn_match.group(2), "Unspecified") if srn_match else None
    srn_country = srn_match.group(1) if srn_match else None

    if srn and srn_valid:
        actor_reg = await fetch_eudamed_actor(srn)
    elif srn and not srn_valid:
        actor_reg = {"lookupStatus": "SKIPPED_INVALID_SRN", "found": False, "actorActive": False, "source": "api.datalake.sante.service.ec.europa.eu", "cacheHit": False}
    else:
        actor_reg = {"lookupStatus": "NOT_REQUESTED", "found": None, "actorActive": None, "source": "api.datalake.sante.service.ec.europa.eu", "cacheHit": False}

    lookup_status = actor_reg.get("lookupStatus", "NOT_REQUESTED")
    mode = (
        "LIVE_EUDAMED_ACTOR_REGISTRY" if lookup_status in ("FOUND", "NOT_FOUND")
        else ("SYNTAX_REJECTED" if lookup_status == "SKIPPED_INVALID_SRN"
              else ("OFFLINE_SYNTAX_FALLBACK" if lookup_status in ("UNAVAILABLE_FALLBACK", "DISABLED") else "DETERMINISTIC_UDI_SYNTAX"))
    )

    emdn_valid = bool(re.fullmatch(r"[A-Z][0-9]{2,12}", emdn)) if emdn else True
    requires_nb = rclass in ("IIa", "IIb", "III", "B", "C", "D")
    nb_valid = bool(re.fullmatch(r"[0-9]{4}", nb)) if nb else (not requires_nb)

    if lookup_status == "FOUND":
        compliant = bool(udi_ok and srn_valid and actor_reg.get("actorActive") is True and emdn_valid)
    elif lookup_status == "NOT_FOUND":
        compliant = False
    else:
        compliant = bool(udi_ok and srn_valid and emdn_valid)

    return {
        "regulationStandard": f"EU {reg} (2017/745 & 2017/746) / Commission Decision (EU) 2025/2371",
        "verificationMode": mode,
        "isCompliantForProcurement": compliant,
        "udiVerification": {"issuingAgency": agency, "syntaxAndCheckDigitValid": udi_ok},
        "actorSrnVerification": {
            "provided": bool(srn),
            "srnFormatValid": srn_valid,
            "actorCountry": actor_reg.get("countryCode") or srn_country,
            "actorRole": actor_reg.get("actorType") or srn_role,
            "eudamedLookupStatus": lookup_status,
            "eudamedActorActive": actor_reg.get("actorActive"),
        },
        "eudamedActorRegistry": actor_reg,
        "emdnVerification": {
            "provided": bool(emdn),
            "emdnFormatValid": emdn_valid,
            "categoryGroup": EMDN_CATEGORY_MAP.get(emdn[0], "General Medical Device") if (emdn and emdn_valid) else None,
        },
        "conformityAssessment": {
            "declaredRiskClass": rclass,
            "requiresNotifiedBodyCertificate": requires_nb,
            "notifiedBodyCodeValid": nb_valid,
        },
        "disclaimer": "Non-binding open-source technical check (MIT, AS IS; not a Notified Body conformity assessment). For signed Ed25519 Verifiable Credentials & full EU compliance suite, see https://iotpay.eu.",
    }
