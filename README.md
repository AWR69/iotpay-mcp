# iotpay-mcp — EU Regulatory Compliance MCP Server (Open-Core)

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

A **self-contained, MIT-licensed Python MCP server** (`src/iotpay_mcp_server/`) providing live, read-only, zero-PII European B2B regulatory compliance checks over **stdio** (local Python or Docker) — with **no API keys required**.

---

## Included Open-Core MCP Tools

### 1. `validate_dora_ict_provider`
Validates ICT third-party service providers for **EU DORA (Regulation (EU) 2022/2554 Art. 28/31)** Register of Information (RoI) compliance:
- Deterministic **ISO 17442 LEI Modulo 97-10** check digit validation
- Live **GLEIF Global LEI Index** lookup (`api.gleif.org`, CC0 1.0 Open Data, 1h in-memory TTL cache):
  - Level-1 entity verification (`ACTIVE` + `ISSUED` status, conformity flag, next renewal date, jurisdiction)
  - Level-2 parent ownership chain (`direct-parent` & `ultimate-parent`, reporting exceptions)
- Non-EU/EEA ultimate parent risk flag & ESA Critical ICT Third-Party Provider (CTPP) concentration watchlist screening across subsidiary + parent names
- European Unique Identifier (EUID) syntax check & EBA ITS (EU) 2024/2956 Annex III ICT service taxonomy (`S01`–`S19`)
- Graceful offline Mod-97 fallback if GLEIF is unreachable

### 2. `verify_eudamed_udi_device`
Verifies medical device & manufacturer identifiers for **EU MDR (2017/745)** and **IVDR (2017/746)**:
- Deterministic **GS1 GTIN-8/12/13/14 Modulo-10** check digit, HIBC, ICCBBA, and Basic UDI-DI syntax verification
- Live **EU Commission DG SANTE EUDAMED Public Actors Data Lake API** lookup (`api.datalake.sante.service.ec.europa.eu/eudamed/actors`, `api-version=v1.0`, 1h in-memory TTL cache) for Actor SRN (`DE-MF-...`, etc.)
- **Strict Zero-PII**: strips all personal PRRC/contact fields (`PRRC_FIRST_NAME`, `PRRC_FAMILY_NAME`, `ACT_EMAIL`, `ACT_TELEPHONE`) before returning or caching
- EMDN nomenclature category mapping & 4-digit Notified Body code verification
- Graceful offline syntax fallback if the EU API is unreachable

---

## Quick Start (Local Stdio / Docker)

### Run with Docker (recommended)
```bash
docker build -t iotpay-mcp .
docker run -i --rm iotpay-mcp
```

### Run locally with Python
```bash
pip install .
iotpay-mcp-server
```

### Claude Desktop / Cursor MCP Configuration
```json
{
  "mcpServers": {
    "iotpay-compliance": {
      "command": "docker",
      "args": ["run", "-i", "--rm", "iotpay-mcp"]
    }
  }
}
```

### Environment Variables (All Optional)
| Variable | Default | Purpose |
| :--- | :--- | :--- |
| `GLEIF_LIVE_LOOKUP_ENABLED` | `true` | Set to `false` for deterministic offline Mod-97 mode |
| `EUDAMED_LIVE_LOOKUP_ENABLED` | `true` | Set to `false` for deterministic offline syntax mode |

---

## Hosted EU Cloud Edition & Open GADS v0.9 Specification (`iotpay.eu`)

Need **cryptographically signed RFC 8785 (JCS) + Ed25519 GADS Envelopes & W3C Verifiable Credentials (`did:web:iotpay.eu`)** across all core endpoints, zero-retention EU RAM execution (`europe-west3` Frankfurt, DE; custom-domain TLS edge ingress via `europe-west4` forwarding over Google's EU backbone), or the flagship **EU Business Partner & Sanctions Compliance Bridge (`eu.iotpay/compliance-verify`)** (combining **4 official free primary sanctions lists: EU FSF, UN SC, US OFAC SDN, UK OFSI**, **Live EU Commission VIES VAT**, **Live GLEIF LEI Level-1/2**, and **EU/DE Reverse-Charge & EN 16931 / XRechnung** rules in a single call)?

- Flagship GADS v0.9 Civic-Bridge MCP endpoint: `https://iotpay.eu/mcp/compliance-verify`
- REST FETCH & Pre-Flight RESOLVE (`< 50 ms` QuoteOffer): `POST https://iotpay.eu/v1/compliance/verify` & `POST https://iotpay.eu/v1/compliance/resolve`
- Open Specifications (MIT): [`specs/compliance-verify.openapi.json`](specs/compliance-verify.openapi.json) & [`specs/gads-envelope-v0.9.schema.json`](specs/gads-envelope-v0.9.schema.json)
- Extended EU Compliance Suite: **EN 16931 / XRechnung 3.0.2 & ZUGFeRD 2.3 PDF/A-3** via official **KoSIT Validator v1.6.3** (`https://iotpay.eu/mcp`, `POST /v1/validate`), **EU FSF / UN SC / US OFAC SDN / UK OFSI Sanctions**, **GDPR PII Redaction**, **German § 14a EnWG Grid Preview**
- Public Live Status, Hosting Truth & Daily Precision/Recall Benchmark: `https://iotpay.eu/status` (`https://iotpay.eu/status.json`)
- Interactive Playground: `https://iotpay.eu/`
- Workflow integrations (Paperless-ngx, n8n, GitHub Action) are included under `integrations/`.

---

## Disclaimer & License

Released under the [MIT License](LICENSE). Provided **AS IS, WITHOUT WARRANTY OF ANY KIND** as a non-binding technical register & syntax check — not a BaFin/ESA audit or MDR Notified Body conformity assessment.
