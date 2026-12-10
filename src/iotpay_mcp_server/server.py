"""
iotpay-mcp Open-Core MCP Server (stdio).
Exposes 2 self-contained EU regulatory compliance tools:
  1. validate_dora_ict_provider  (ISO 17442 LEI Mod-97 + live api.gleif.org Level-1/2 + DORA RoI)
  2. verify_eudamed_udi_device   (GS1/HIBC/ICCBBA UDI-DI + live EU SANTE EUDAMED Actors API + EMDN)
"""

from __future__ import annotations

import json
from typing import Optional

from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations

from iotpay_mcp_server.eudamed import verify_eudamed_udi_device_logic
from iotpay_mcp_server.gleif import validate_dora_ict_provider_logic

mcp = FastMCP(
    "iotpay-mcp",
    instructions=(
        "EU Regulatory Compliance MCP Server (Open-Core): live GLEIF Level-1/2 DORA ICT provider validation "
        "and live EU Commission DG SANTE EUDAMED Actor SRN & UDI-DI verification. Read-only, zero PII retention."
    ),
)


@mcp.tool(
    name="validate_dora_ict_provider",
    description=(
        "Validates ICT third-party service providers for EU DORA (Regulation (EU) 2022/2554) Register of Information (RoI) compliance: "
        "verifies 20-character ISO 17442 LEI Modulo 97-10 check digits, queries the live GLEIF Global LEI Index (api.gleif.org, CC0 Open Data) "
        "for Level-1 ACTIVE/ISSUED status and Level-2 direct/ultimate parent chains, validates EUID syntax and EBA ITS (EU) 2024/2956 Annex III "
        "ICT service codes (S01-S19), and screens ESA CTPP and non-EU/EEA parent concentration risk. Read-only, zero PII retention."
    ),
    annotations=ToolAnnotations(
        title="DORA ICT Provider & Live GLEIF LEI Check",
        readOnlyHint=True,
        destructiveHint=False,
        idempotentHint=True,
        openWorldHint=True,
    ),
)
async def validate_dora_ict_provider(
    provider_lei: str,
    provider_name: Optional[str] = None,
    euid: Optional[str] = None,
    ict_service_code: str = "S01",
    supports_critical_function: bool = True,
    country_code: str = "DE",
) -> str:
    """Validate an ICT provider LEI against GLEIF Level-1/2 and DORA Art. 28/31 rules."""
    result = await validate_dora_ict_provider_logic(
        provider_lei=provider_lei,
        provider_name=provider_name,
        euid=euid,
        ict_service_code=ict_service_code,
        supports_critical_function=supports_critical_function,
        country_code=country_code,
    )
    return json.dumps(result, indent=2)


@mcp.tool(
    name="verify_eudamed_udi_device",
    description=(
        "Verifies EU Medical Device Regulation (MDR 2017/745) and IVDR (2017/746) device and manufacturer identifiers: "
        "GS1 GTIN-14 Modulo-10 check digit, Basic UDI-DI, HIBC/ICCBBA syntax, live EU Commission DG SANTE EUDAMED Actor SRN lookup "
        "(api.datalake.sante.service.ec.europa.eu/eudamed/actors — verifying Active status, actor type, and country), "
        "EMDN nomenclature code, and 4-digit Notified Body number. Read-only, zero PII retention (personal PRRC/contact fields stripped)."
    ),
    annotations=ToolAnnotations(
        title="EUDAMED UDI-DI & Live Actor SRN Check",
        readOnlyHint=True,
        destructiveHint=False,
        idempotentHint=True,
        openWorldHint=True,
    ),
)
async def verify_eudamed_udi_device(
    udi_di: str,
    actor_srn: Optional[str] = None,
    emdn_code: Optional[str] = None,
    regulation: str = "MDR",
    risk_class: str = "IIa",
    notified_body_code: Optional[str] = None,
) -> str:
    """Verify a medical device UDI-DI and optional Actor SRN against the official EU SANTE EUDAMED API."""
    result = await verify_eudamed_udi_device_logic(
        udi_di=udi_di,
        actor_srn=actor_srn,
        emdn_code=emdn_code,
        regulation=regulation,
        risk_class=risk_class,
        notified_body_code=notified_body_code,
    )
    return json.dumps(result, indent=2)


def main() -> None:
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
