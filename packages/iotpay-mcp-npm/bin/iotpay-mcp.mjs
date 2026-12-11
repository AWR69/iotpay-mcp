#!/usr/bin/env node
/**
 * iotpay-mcp — Zero-dependency MCP stdio-to-Streamable-HTTP bridge.
 * Connects Claude Desktop, Cursor, Windsurf, or Cline to https://iotpay.eu/mcp*
 * License: MIT | Free Technical Preview (§ 521 BGB), Zero-PII RAM execution.
 */
import readline from "node:readline";

const NICHE_ENDPOINTS = {
  "compliance-verify": "https://iotpay.eu/mcp/compliance-verify",
  "en16931": "https://iotpay.eu/mcp",
  "en16931-validator": "https://iotpay.eu/mcp",
  "sanctions-kyb": "https://iotpay.eu/mcp/sanctions-kyb",
  "privacy-pii-shield": "https://iotpay.eu/mcp/privacy-pii-shield",
  "de-grid-oracle": "https://iotpay.eu/mcp/de-grid-oracle",
  "eudamed-udi-verify": "https://iotpay.eu/mcp/eudamed-udi-verify",
  "dora-ict-oracle": "https://iotpay.eu/mcp/dora-ict-oracle",
};

function parseArgs(argv) {
  let niche = process.env.IOTPAY_NICHE || "en16931";
  let url = process.env.IOTPAY_MCP_URL || "";
  for (let i = 2; i < argv.length; i++) {
    if ((argv[i] === "--niche" || argv[i] === "-n") && argv[i + 1]) {
      niche = argv[++i].trim().toLowerCase();
    } else if (argv[i] === "--url" && argv[i + 1]) {
      url = argv[++i].trim();
    } else if (argv[i] === "--help" || argv[i] === "-h") {
      process.stderr.write(
        "Usage: iotpay-mcp [--niche compliance-verify|en16931|sanctions-kyb|privacy-pii-shield|de-grid-oracle|eudamed-udi-verify|dora-ict-oracle] [--url https://iotpay.eu/mcp]\n"
      );
      process.exit(0);
    }
  }
  return url || NICHE_ENDPOINTS[niche] || NICHE_ENDPOINTS.en16931;
}

const targetUrl = parseArgs(process.argv);
let sessionId = "";

const rl = readline.createInterface({ input: process.stdin, crlfDelay: Infinity });

rl.on("line", async (line) => {
  const trimmed = line.trim();
  if (!trimmed) return;
  let parsedId = null;
  try {
    const reqObj = JSON.parse(trimmed);
    parsedId = reqObj?.id ?? null;
    const headers = {
      "Content-Type": "application/json",
      "Accept": "application/json, text/event-stream",
      "User-Agent": "iotpay-mcp-npm/0.9.5",
    };
    if (sessionId) headers["Mcp-Session-Id"] = sessionId;

    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 30000);
    const resp = await fetch(targetUrl, {
      method: "POST",
      headers,
      body: trimmed,
      signal: controller.signal,
    });
    clearTimeout(timer);

    const newSid = resp.headers.get("mcp-session-id");
    if (newSid) sessionId = newSid;

    if (resp.status === 202) return; // JSON-RPC notification accepted
    const bodyText = await resp.text();
    if (bodyText.trim()) {
      process.stdout.write(bodyText.trim() + "\n");
    }
  } catch (err) {
    if (parsedId !== null) {
      process.stdout.write(
        JSON.stringify({
          jsonrpc: "2.0",
          id: parsedId,
          error: { code: -32000, message: `Bridge error: ${err?.message || err}` },
        }) + "\n"
      );
    }
  }
});
