# iotpay.eu — Deterministic EU Compliance Oracles (MCP, REST & Workflow Plugins)

[![Website](https://img.shields.io/badge/Live_Playground-iotpay.eu-10b981)](https://iotpay.eu)
[![Glama MCP Directory](https://img.shields.io/badge/Glama-MCP_Directory-10b981)](https://glama.ai/mcp/servers)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![MCP Protocol](https://img.shields.io/badge/MCP-2025--03--26-0ea5e9)](https://iotpay.eu/.well-known/mcp-manifests.json)

**Zero-Hallucination European Compliance & Validation Oracles** for AI agents, CI/CD pipelines, DMS/ERP systems, and automation workflows.
Every check runs deterministically in **volatile EU RAM (Zero-PII retention)** and returns a **cryptographically signed Ed25519 W3C Verifiable Credential** (`did:web:iotpay.eu`).

> **Legal Notice (Pre-GmbH Open-Source & Technical Preview, § 521 BGB):**
> Free of charge (0.00 EUR) non-binding technical format & registry verification without warranty. No legal, tax, or MDR conformity advice.

---

## 6 Active Oracles (`https://iotpay.eu`)

| Oracle Namespace | Standard / Trigger | MCP Streamable-HTTP | REST Endpoint |
| :--- | :--- | :--- | :--- |
| `eu.iotpay/en16931-validator` | EN 16931 / XRechnung 3.0.2 / ZUGFeRD | `https://iotpay.eu/mcp` | `POST /v1/validate` |
| `eu.iotpay/sanctions-kyb` | EU Financial Sanctions (FSF) & UN Lists | `https://iotpay.eu/mcp/sanctions-kyb` | `POST /v1/sanctions/screen` |
| `eu.iotpay/privacy-pii-shield` | GDPR PII Redaction (IBAN, Tax-ID, HRB) | `https://iotpay.eu/mcp/privacy-pii-shield` | `POST /v1/privacy/redact` |
| `eu.iotpay/eudamed-udi-verify` | EU MDR/IVDR UDI-DI, Actor SRN & EMDN | `https://iotpay.eu/mcp/eudamed-udi-verify` | `POST /v1/eudamed/verify` |
| `eu.iotpay/dora-ict-oracle` | DORA Art. 28/31 LEI (Mod 97-10) & CTPP | `https://iotpay.eu/mcp/dora-ict-oracle` | `POST /v1/dora/validate` |
| `eu.iotpay/de-grid-oracle` | German § 14a EnWG & BNetzA SMARD | `https://iotpay.eu/mcp/de-grid-oracle` | `POST /v1/grid/quote` |

Try any oracle interactively in your browser: **[https://iotpay.eu/playground](https://iotpay.eu/playground)**

---

## Quick Start (Claude Desktop, Cursor, Windsurf, CLI)

### Option 1: Direct Streamable HTTP (`mcp.json` / `claude_desktop_config.json`)
```json
{
  "mcpServers": {
    "iotpay-en16931": { "type": "http", "url": "https://iotpay.eu/mcp" },
    "iotpay-sanctions": { "type": "http", "url": "https://iotpay.eu/mcp/sanctions-kyb" },
    "iotpay-eudamed": { "type": "http", "url": "https://iotpay.eu/mcp/eudamed-udi-verify" },
    "iotpay-dora": { "type": "http", "url": "https://iotpay.eu/mcp/dora-ict-oracle" }
  }
}
```

### Option 2: Zero-Dependency Stdio Bridge (`packages/iotpay-mcp-npm` & `packages/iotpay-mcp-py`)
```bash
# Node.js (>= 18)
npx -y iotpay-mcp --niche sanctions-kyb

# Python (>= 3.10)
uvx iotpay-mcp --niche dora-ict-oracle
```

---

## Workflow Integrations Included in This Repo

1. **Paperless-ngx E-Invoice Post-Consume Hook** (`integrations/paperless-ngx/post_consume_en16931.py`): Automatically extracts XML from XRechnung/ZUGFeRD invoices, checks EN 16931 compliance, and appends the Ed25519 proof hash as a document note.
2. **GitHub Action: EU Compliance & GDPR PII Gate** (`integrations/github-action/action.yml`): Scans pull requests for leaked IBAN/Tax-ID/HRB PII or validates XML invoice fixtures and DORA vendor LEIs in CI.
3. **n8n Community Node & Workflow Template** (`integrations/n8n-node-iotpay/`): Ready-to-use n8n node + supplier onboarding workflow (`EU Sanctions + DORA LEI`).
4. **Embeddable § 14a EnWG Grid-Fee Calculator** (`integrations/enwg14a-widget/enwg14a-widget.js`): Zero-ads `<iotpay-enwg14a-widget>` web component (`https://iotpay.eu/widgets/enwg14a.js`).

---

## Glama MCP Directory & Online Testing

Discover and inspect our MCP connectors on the [Glama MCP Server Directory](https://glama.ai/mcp/servers):
- Browse all available tools, input schemas, and uptime metrics.
- Test endpoints directly online via [MCP Inspector](https://glama.ai/mcp/inspector) or on [iotpay.eu/playground](https://iotpay.eu/playground).
