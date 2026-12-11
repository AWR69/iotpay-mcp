"""Stdio-to-Streamable-HTTP MCP bridge for https://iotpay.eu/mcp* (zero external dependencies)."""
import argparse
import json
import os
import sys
import urllib.error
import urllib.request

NICHE_ENDPOINTS = {
    "compliance-verify": "https://iotpay.eu/mcp/compliance-verify",
    "en16931": "https://iotpay.eu/mcp",
    "en16931-validator": "https://iotpay.eu/mcp",
    "sanctions-kyb": "https://iotpay.eu/mcp/sanctions-kyb",
    "privacy-pii-shield": "https://iotpay.eu/mcp/privacy-pii-shield",
    "de-grid-oracle": "https://iotpay.eu/mcp/de-grid-oracle",
    "eudamed-udi-verify": "https://iotpay.eu/mcp/eudamed-udi-verify",
    "dora-ict-oracle": "https://iotpay.eu/mcp/dora-ict-oracle",
}


def resolve_endpoint(niche: str, url: str) -> str:
    if url:
        return url.strip()
    return NICHE_ENDPOINTS.get(niche.strip().lower(), NICHE_ENDPOINTS["en16931"])


def forward_jsonrpc_line(line: str, target_url: str, session_id: str) -> tuple[str, str]:
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
        "User-Agent": "iotpay-mcp-py/0.9.5",
    }
    if session_id:
        headers["Mcp-Session-Id"] = session_id

    req = urllib.request.Request(
        target_url,
        data=line.encode("utf-8"),
        method="POST",
        headers=headers,
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        new_sid = resp.headers.get("Mcp-Session-Id") or session_id
        if resp.status == 202:
            return "", new_sid
        body = resp.read().decode("utf-8", errors="replace").strip()
        return body, new_sid


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="iotpay.eu MCP stdio-to-HTTP bridge")
    parser.add_argument(
        "--niche",
        default=os.getenv("IOTPAY_NICHE", "en16931"),
        choices=sorted(NICHE_ENDPOINTS.keys()),
    )
    parser.add_argument("--url", default=os.getenv("IOTPAY_MCP_URL", ""))
    args = parser.parse_args(argv)

    target_url = resolve_endpoint(args.niche, args.url)
    session_id = ""

    for raw in sys.stdin:
        line = raw.strip()
        if not line:
            continue
        req_id = None
        try:
            parsed = json.loads(line)
            if isinstance(parsed, dict):
                req_id = parsed.get("id")
            out, session_id = forward_jsonrpc_line(line, target_url, session_id)
            if out:
                sys.stdout.write(out + "\n")
                sys.stdout.flush()
        except Exception as exc:
            if req_id is not None:
                sys.stdout.write(
                    json.dumps({
                        "jsonrpc": "2.0",
                        "id": req_id,
                        "error": {"code": -32000, "message": f"Bridge error: {exc}"},
                    })
                    + "\n"
                )
                sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
