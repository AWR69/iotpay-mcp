#!/usr/bin/env python3
"""GitHub Action entrypoint calling iotpay.eu Zero-PII compliance oracles (MIT)."""
import json
import os
import sys
import urllib.request
from pathlib import Path

BASE_URL = os.getenv("IOTPAY_BASE_URL", "https://iotpay.eu").rstrip("/")
TEXT_EXTS = {".txt", ".md", ".json", ".yaml", ".yml", ".csv", ".log"}
IGNORE_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv"}


def post_json(path: str, payload: dict) -> dict:
    req = urllib.request.Request(
        f"{BASE_URL}{path}",
        data=json.dumps(payload).encode("utf-8"),
        method="POST",
        headers={"Content-Type": "application/json", "User-Agent": "iotpay-github-action/0.9.5"},
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def scan_pii(target: Path) -> list[str]:
    hits = []
    files = [target] if target.is_file() else [
        p for p in target.rglob("*")
        if p.is_file() and p.suffix.lower() in TEXT_EXTS and not (set(p.parts) & IGNORE_DIRS)
    ]
    for fp in files[:30]:
        content = fp.read_text(encoding="utf-8", errors="ignore")[:20000]
        if not content.strip():
            continue
        vc = post_json("/v1/privacy/redact", {"raw_text": content})
        subj = vc.get("credentialSubject") or {}
        count = int(subj.get("redactionsCount") or 0)
        if count > 0:
            hits.append(f"{fp}: {count} PII entity match(es)")
    return hits


def validate_dora_lei(lei: str) -> bool:
    vc = post_json("/v1/dora/validate", {"provider_lei": lei, "provider_name": "CI Vendor Check"})
    return bool((vc.get("credentialSubject") or {}).get("isRoIReady"))


def main() -> int:
    mode = os.getenv("INPUT_MODE", "pii-scan").strip().lower()
    target = Path(os.getenv("INPUT_TARGET_PATH", "."))
    fail = os.getenv("INPUT_FAIL_ON_FINDINGS", "true").lower() == "true"

    if mode == "dora-lei":
        lei = os.getenv("INPUT_PROVIDER_LEI", "").strip()
        ok = validate_dora_lei(lei)
        print(f"[iotpay-action] DORA LEI {lei} valid={ok}")
        return 0 if (ok or not fail) else 1

    if mode == "en16931":
        xml_files = [target] if target.is_file() else list(target.rglob("*.xml"))[:20]
        invalid = []
        for xf in xml_files:
            req = urllib.request.Request(
                f"{BASE_URL}/v1/validate",
                data=xf.read_bytes()[:512000],
                method="POST",
                headers={"Content-Type": "application/xml", "User-Agent": "iotpay-github-action/0.9.5"},
            )
            with urllib.request.urlopen(req, timeout=20) as resp:
                vc = json.loads(resp.read().decode("utf-8"))
            subj = vc.get("credentialSubject") or {}
            if not (subj.get("isValid") or subj.get("isCompliant")):
                invalid.append(str(xf))
        print(f"[iotpay-action] EN16931 invalid files: {invalid}")
        return 1 if (invalid and fail) else 0

    hits = scan_pii(target)
    print(f"[iotpay-action] PII scan findings: {hits}")
    return 1 if (hits and fail) else 0


if __name__ == "__main__":
    raise SystemExit(main())
