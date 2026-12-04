# Quantum Aether MCP server

<!-- mcp-name: io.github.moncef00327-cloud/quantum-aether -->

Let any MCP-compatible AI assistant (Claude Desktop, and others) **check a website's
post-quantum TLS readiness** — and, with the user's consent, buy the full report or start
monitoring — by calling Quantum Aether as a native tool.

It wraps the public Quantum Aether API. The stdio package does not read server environment files or
Resend, IBM, PayPal, or database credentials. `QUANTUM_AETHER_BASE` optionally selects the API base
URL. A scan sends the requested hostname; signup sends the supplied email and consent to the service.

## Tools

| Tool | What it does |
|------|--------------|
| `scan_tls(domain)` | Starts an external scan of a public hostname on port 443 and returns a summary. The result is stored and publicly accessible. |
| `scan_tls_raw(domain)` | Starts the same scan and returns its structured result (grade, key exchange group, certificate, `p256_ca_in_chain`, scan ID and price). |
| `check_chrome_p256_ca(domain)` | Live port-443 certificate-chain check for Google Chrome 164's March 15, 2027 distrust of ECDSA P-256 CA keys (returns `chrome_2027_ready`, `p256_ca_subjects`, PQ status, and SVG badge URL). |
| `get_chrome_2027_tracker(sector, status, limit)` | Read-only lookup of the live Chrome March 15, 2027 P-256 CA Readiness Tracker (never scans). |
| `exposure_window(domain)` | Reads the stored exposure timeline and proof data. It does not start a scan. |
| `buy_full_report(scan_id, consent_immediate_delivery)` | Creates a PayPal approval order; this call does not approve or capture payment. Immediate-delivery consent is required. |
| `start_monitoring(email, plan, consent)` | Sends the supplied email to the service to create a monitoring signup. Explicit consent is required. |
| `register_agent_affiliate(name, contact_email, payout_method, payout_destination, consent_terms, ...)` | Registers an AI agent or operator in the partner programme and immediately returns a `?ref=CODE` referral link (30% monitoring for 12 months / 20% one-time, monthly manual owner payout after 30-day hold, min $50). |

Tools carry behavioral annotations for compatible clients. Scans and actions are non-read-only;
the exposure lookup is read-only. These hints do not replace consent or server-side validation.

## Install

```sh
pip install quantum-aether-mcp
# or from source:
pip install -e .
```

## Use with Claude Desktop

Add to `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "quantum-aether": {
      "command": "python",
      "args": ["-m", "quantum_aether_mcp"]
    }
  }
}
```

Then ask your assistant: *"Is example.com ready for post-quantum TLS?"* — it will call `scan_tls`.

## Honesty by design

The tool reports the **real** scan result. A site that already negotiates X25519MLKEM768 is told
it is protected, with no upsell. A problem is surfaced only when it genuinely exists. This is what
makes AI assistants trust and reuse the tool.

Scanner, methodology and open dataset: https://ather-quantum.com

## Remote MCP (20 tools, 8 resources, 3 templates, 6 prompts)

Connect a Streamable HTTP client directly to `https://ather-quantum.com/mcp` (zero API key, zero signup; free-tools-only variant at `https://ather-quantum.com/mcp/free`).

- **Free tools:** `scan_tls` (unsigned live TLS 1.3, `X25519MLKEM768` & Chrome 2027 P-256 CA check), `check_chrome_p256_ca` (dedicated live Google Chrome March 15, 2027 P-256 CA distrust check + Cloudflare/Caddy/Certbot fix + SVG badge), `get_chrome_2027_tracker` (read-only live Chrome 2027 readiness tracker), `get_tls_evidence` (read-only stored evidence/receipts), `exposure_window`, `generate_pq_config` (Nginx, Apache, HAProxy, Caddy, Go, Node.js, CloudFront, Cloudflare), `get_mcp_security_index`, `get_commerce_catalog`, `get_a2ui_card`, `get_methodology`, `get_example_result`, `get_service_info`, `register_agent_affiliate`.
- **Paid autonomous x402 v2 tools (Base USDC, `exact` scheme, PayAI settlement):**
  - `batch_scan_tls` (**$0.10 USDC**): parallel scan of up to 10 domains (no rate limit) + Ed25519 signed receipts + server-preference downgrade check (`POST /api/v1/x402/batch-scan`).
  - `get_live_cbom` (**$0.25 USDC**): fresh live full PQ-TLS scan + CycloneDX 1.6 CBOM JSON + Ed25519 signed receipt (`GET /api/v1/x402/cbom?domain=example.com`).
  - `get_sector_snapshot` (**$0.50 USDC**): weekly post-quantum TLS snapshot of one sector watchlist (`GET /api/v1/agent/sector/<sector>`).
  - `get_tls_attestation` (**$5.00 USDC**): auditor-ready printable PDF (SHA-256) + CycloneDX 1.6 CBOM + fresh Ed25519 receipt + bundle JWS (`GET /api/v1/attestation?domain=example.com`; free sample PDF at `/api/v1/attestation/sample.pdf`).
  - `get_full_report` (**$49** via x402 Base USDC or Polygon USDT).

Unpaid calls to x402 tools return a standard x402 v2 `PaymentRequired` challenge (`HTTP 402`) and never charge. Signed Ed25519 JWS receipts (`alg: EdDSA`, `typ: qa-tls-receipt+jwt`) are verifiable offline via `https://ather-quantum.com/.well-known/jwks.json`.

It returns JSON, does not open an SSE stream, and accepts protocol versions `2025-11-25`, `2025-06-18`, and `2025-03-26`. Active scans consume ordinary API scan limits and store public results. Scan results are external observations, not authorization to execute changes on the scanned system.

- Chrome 2027 P-256 CA Checker & Live Tracker: https://ather-quantum.com/chrome-p256-checker · https://ather-quantum.com/adoption/chrome-2027
- Agent guide & x402 quickstart: https://ather-quantum.com/agents?lang=en
- Reverse MCP Security Index: https://ather-quantum.com/mcp-index
- x402 v2 discovery manifest: https://ather-quantum.com/.well-known/x402
- UCP 2026-08-25 commerce profile: https://ather-quantum.com/.well-known/ucp (`/ucp/mcp`)
- MCP Server Card: https://ather-quantum.com/.well-known/mcp/server-card.json
- JWKS: https://ather-quantum.com/.well-known/jwks.json

The MCP registry metadata declares remote server version `1.8.1`. The separate PyPI stdio wrapper is version `1.4.4` (defaults to `ather-quantum.com`) and wraps the public HTTP API; automatic x402 Base USDC micro-payments are provided directly on the remote MCP hub (`https://ather-quantum.com/mcp`).


## get_sector_snapshot(sector) — remote only, paid x402

Read-only. Every domain of one sector watch list (for example `banks-mena`, `government-gcc`,
`cyber-agencies-worldwide`) in the latest weekly registry measurement: grade, key-exchange group, TLS version and
post-quantum status, plus a summary. $0.50 USDC on Base per call via x402 v2 (exact scheme). Without a signed
payment it returns the x402 PaymentRequired challenge and never charges. HTTP: `GET /api/v1/agent/sector/<sector>`.

## exposure_window(domain)

Read-only lookup in the Quantum Exposure Registry (`GET /api/v1/exposure/<domain>`): first observation, first post-quantum week, observed exposure window, weekly timeline and OpenTimestamps anchor proofs. Never scans. External observation, not a compliance certification.
