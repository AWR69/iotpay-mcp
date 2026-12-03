#!/usr/bin/env python3
"""
Paperless-ngx Post-Consume Hook: Deterministic EN 16931 / XRechnung Verification via iotpay.eu
Free Open-Source Pre-GmbH Preview (§ 521 BGB) — Zero-PII volatile RAM execution.

Usage in Paperless-ngx docker-compose.yml:
  PAPERLESS_POST_CONSUME_SCRIPT=/usr/src/paperless/scripts/post_consume_en16931.py
"""
import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

try:
    import defusedxml.ElementTree as DefusedET
except ImportError:  # pragma: no cover
    DefusedET = None

IOTPAY_VALIDATE_URL = os.getenv("IOTPAY_VALIDATE_URL", "https://iotpay.eu/v1/validate")
MAX_XML_BYTES = 1024 * 1024  # 1 MiB DoS guard


def extract_invoice_xml(file_path: Path) -> str:
    """Extracts XML from raw .xml files or embedded ZUGFeRD/Factur-X XML inside PDF bytes."""
    raw = file_path.read_bytes()
    if file_path.suffix.lower() == ".xml":
        text = raw.decode("utf-8", errors="ignore")
    else:
        # Look for embedded CrossIndustryInvoice / UBL Invoice XML stream in Factur-X/ZUGFeRD PDF
        m = re.search(
            rb"(<(?:\w+:)?(?:CrossIndustryInvoice|Invoice)\b.*?</(?:\w+:)?(?:CrossIndustryInvoice|Invoice)>)",
            raw,
            flags=re.DOTALL,
        )
        if not m:
            return ""
        text = m.group(1).decode("utf-8", errors="ignore")

    if len(text.encode("utf-8")) > MAX_XML_BYTES:
        raise ValueError("Invoice XML exceeds 1 MiB limit")
    if DefusedET is not None:
        DefusedET.fromstring(text)
    return text


def validate_via_iotpay(xml_text: str) -> dict:
    req = urllib.request.Request(
        IOTPAY_VALIDATE_URL,
        data=xml_text.encode("utf-8"),
        method="POST",
        headers={
            "Content-Type": "application/xml",
            "Accept": "application/json",
            "User-Agent": "paperless-ngx-iotpay-hook/0.9.5",
        },
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def tag_paperless_document(doc_id: str, valid: bool, vc: dict) -> None:
    base_url = os.getenv("PAPERLESS_URL", "").rstrip("/")
    token = os.getenv("PAPERLESS_API_TOKEN", "").strip()
    if not base_url or not token or not doc_id:
        return
    note_text = (
        f"[iotpay.eu EN 16931 Check] Status: {'VALID' if valid else 'INVALID'} | "
        f"Issuer: {vc.get('issuer', 'did:web:iotpay.eu')} | "
        f"ProofHash: {vc.get('credentialSubject', {}).get('payloadSha256', '')}"
    )
    note_req = urllib.request.Request(
        f"{base_url}/api/documents/{doc_id}/notes/",
        data=json.dumps({"note": note_text}).encode("utf-8"),
        method="POST",
        headers={
            "Authorization": f"Token {token}",
            "Content-Type": "application/json",
        },
    )
    with urllib.request.urlopen(note_req, timeout=15) as _:
        pass


def main() -> int:
    doc_id = sys.argv[1] if len(sys.argv) > 1 else os.getenv("DOCUMENT_ID", "")
    src_path = Path(
        sys.argv[5] if len(sys.argv) > 5 else os.getenv("DOCUMENT_SOURCE_PATH", "")
    )
    if not src_path or not src_path.exists():
        print(f"[iotpay-paperless] Skipped: source file not found ({src_path})")
        return 0

    xml_text = extract_invoice_xml(src_path)
    if not xml_text:
        print(f"[iotpay-paperless] No EN 16931 / XRechnung XML found in {src_path.name}")
        return 0

    vc = validate_via_iotpay(xml_text)
    subj = vc.get("credentialSubject") or {}
    is_valid = bool(subj.get("isValid") or subj.get("isCompliant") or subj.get("status") == "VALID")
    tag_paperless_document(doc_id, is_valid, vc)
    print(json.dumps({"document_id": doc_id, "en16931_valid": is_valid, "issuer": vc.get("issuer")}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
