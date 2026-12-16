# iotpay.eu — EU Business Compliance Infrastructure (REST, OpenAPI & MCP)

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

**Deterministic European B2B Compliance Infrastructure** for ERPs, workflow engines (`n8n`, `Paperless-ngx`), and AI agents — executing strictly in volatile EU RAM (`europe-west3`, Frankfurt, Germany) with **Zero Data Retention** and unified **RFC 8785 (JCS) + Ed25519** cryptographic audit evidence (`did:web:iotpay.eu`).

---

## Core Compliance Suite (Zone A)

| Module | Namespace | MCP Streamable HTTP | REST Endpoint |
| :--- | :--- | :--- | :--- |
| **1. iotpay Verify** *(Flagship)* | `eu.iotpay/compliance-verify` | `https://iotpay.eu/mcp/compliance-verify` | `POST /v1/compliance/verify` · `POST /v1/compliance/resolve` |
| **2. iotpay Invoice Gate** | `eu.iotpay/en16931-validator` | `https://iotpay.eu/mcp` | `POST /v1/validate` |
| **3. iotpay Privacy [Alpha]** | `eu.iotpay/privacy-pii-shield` | `https://iotpay.eu/mcp/privacy-pii-shield` | `POST /v1/privacy/redact` |
| **4. iotpay Evidence & Trust** | `did:web:iotpay.eu` | RFC 8785 JCS + Ed25519 | `/verify` (Offline) · `/trust` · `/status` |

### Key Capabilities
- **iotpay Verify (`eu.iotpay/compliance-verify`)**: 1-call Civic-Bridge checking **4 official free primary sanctions lists** (EU FSF, UN SC, US OFAC SDN, UK OFSI — zero OpenSanctions), **Live EU VIES** VAT IDs (with per-country circuit-breaker), **Live GLEIF Level-1/2 LEI** & parent chains (including optional `profile: "dora_roi"` for DORA Art. 28/31 & ESA CTPP), plus EU-27 VAT Reverse-Charge (`§ 13b UStG`) & e-invoicing rules. Deterministic 3-tier verdict: `CLEAR / REVIEW / HIT`.
- **iotpay Invoice Gate (`eu.iotpay/en16931-validator`)**: Official **KoSIT Validator v1.6.3** XSD & Schematron validation for **XRechnung 3.0.2**, **OpenPeppol BIS Billing 3.0**, **CEN EN 16931 (UBL/CII)**, and **ZUGFeRD 2.3 / Factur-X PDF/A-3** (in-memory XML extraction) with DE/EN plain-text error explanations and `PASS / REVIEW / FAIL` gate semantics. Pure technical validation layer (not a Peppol Access Point or PDP).
- **iotpay Privacy [Alpha] (`eu.iotpay/privacy-pii-shield`)**: Deterministic in-memory GDPR PII redaction (IBAN, VAT ID, Tax-ID, HRB, emails, phone numbers) before passing prompts to external LLMs.
- **iotpay Evidence**: Every core response is canonicalized via **RFC 8785 (JCS)** and signed with **Ed25519**, verifiable 100 % offline in the browser at [`https://iotpay.eu/verify`](https://iotpay.eu/verify).

---

## Quick Start (MCP Streamable HTTP · Claude / Cursor · CLI)

### 1. Remote MCP Streamable HTTP (Zero Install)
```json
{
  "mcpServers": {
    "iotpay-verify": { "type": "http", "url": "https://iotpay.eu/mcp/compliance-verify" },
    "iotpay-invoice": { "type": "http", "url": "https://iotpay.eu/mcp" },
    "iotpay-privacy": { "type": "http", "url": "https://iotpay.eu/mcp/privacy-pii-shield" }
  }
}
```

### 2. Local Stdio Bridge (`npx` / `uvx`)
```bash
npx -y iotpay-mcp --niche compliance-verify
npx -y iotpay-mcp --niche en16931
# or with Python uvx:
uvx iotpay-mcp --niche compliance-verify
```

### 3. Free Developer API-Key (250 Credits / Rolling 30-Day Cycle)
- Self-service registration & SDKs (Python `iotpay` + TypeScript `@iotpay/sdk`): [`https://iotpay.eu/developers`](https://iotpay.eu/developers)
- Interactive Live Playground: [`https://iotpay.eu/`](https://iotpay.eu/)
- Public Trust Center & Compliance Pack (GCP ISO-27001/C5, Bitkom-AVV Draft, TOMs): [`https://iotpay.eu/trust`](https://iotpay.eu/trust)
- Live Status, EU-27 Matrix & Daily 1,000-Case Sanctions Benchmark: [`https://iotpay.eu/status`](https://iotpay.eu/status)
- Open Specifications (MIT): [`specs/compliance-verify.openapi.json`](specs/compliance-verify.openapi.json) · [`specs/gads-envelope-v0.9.schema.json`](specs/gads-envelope-v0.9.schema.json)
- Workflow Integrations (`n8n` Community Node + 5 templates, `Paperless-ngx` hook, `GitHub Action`): [`integrations/`](integrations/)

---

## License & Scope

Released under the [MIT License](LICENSE). Pre-GmbH Open-Source & Free Technical Preview (0.00 EUR, `§ 521 BGB`) — pure deterministic technical verification layer without payment execution (no ZAG/BaFin service), legal advice (`§ 2 RDG`), or tax advice (`§ 2 StBerG`).
