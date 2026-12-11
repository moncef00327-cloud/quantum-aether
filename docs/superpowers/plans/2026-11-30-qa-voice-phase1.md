# qa-voice Phase 1 (outbound) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Stand up an independent `qa-voice` service that mints LiveKit call tokens, serves a 3-language `/call` page, and records each finished call (web or phone) as a lead in the main app's sales DB with an owner email.

**Architecture:** New standalone Flask app at `/root/qa-voice` (own venv with `livekit-api`, own `systemd` unit on `127.0.0.1:8010`). Caddy path-routes `/call` and `/api/voice/*` on ather-quantum.com to it (same origin). The only bridge to the payments app is one authenticated endpoint `POST /api/internal/voice-lead` that owns `sales_db` + mailer. The LiveKit agent `customer-support-11b8` is managed by the owner and is NOT touched.

**Tech Stack:** Python/Flask, gunicorn, `livekit-api` 2.0.1, vendored `livekit-client` 2.25.0 UMD, Caddy, SQLite (existing `sales_db`).

**Spec:** `docs/superpowers/specs/2026-11-30-voice-agent-bridge-design.md` (APPROVED 2026-11-30 section).

## Global Constraints
- Do NOT modify the LiveKit agent/project; agent name `customer-support-11b8`; server URL `wss://quantum-aether-voice-lszs79zf.livekit.cloud`.
- Secrets (`LIVEKIT_API_KEY`, `LIVEKIT_API_SECRET`, `QA_VOICE_SUMMARY_SECRET`, `QA_BRIDGE_SECRET`) only in `/etc/quantum_saas.env`; never printed in chat or committed. `livekit-api` only in the qa-voice venv, never the payments app.
- Token TTL = 10 min; room `qa-web-<rand>`; identity `caller-<rand>`; grant `room_join` for that room only.
- Call cap = 4 min: send `TIME_UP` on topic `lk.chat` at 3:30, disconnect at 4:00; disconnect when the agent leaves.
- CORS allow-list EXACTLY `https://ather-quantum.com` and `https://moncef00327-cloud.github.io`; handle `OPTIONS`.
- Summary email → `contact@mail.ather-quantum.com` via existing `mailer.py` (From "Quantum Aether Team"); header `X-Voice-Secret`.
- `livekit-client` 2.25.0 self-hosted under `/static` (no CDN). Privacy copy (ar/en/de): "We don't record audio; we keep a written summary of the call to follow up your request."
- No price/plan data hardcoded (that's Phase 2). Do not change any payment setting. Caddy edited via `caddy validate` + `reload` with a backup, never restart. Deploy follows AGENTS.md; never touch `data/family_dns_blocked.json`.

## Review Focus
- **Missing/invalid LiveKit env keys** → `/api/voice/token` returns `503` with a clear message, never a 500 or a stack trace that leaks config. (Task 1)
- **CORS preflight** → `OPTIONS` from the two allowed origins returns the allow headers; any other origin gets no allow header. (Task 1)
- **Summary without/with wrong `X-Voice-Secret`** → `401`, no lead written, no email. (Task 2)
- **Phone payload with no page fields** (`+14843174090`, same agent) → still saved with `source=phone`; web payload → `source=web`. (Task 2/3)
- **Bridge target (main app) failing** → summary returns `5xx` (so LiveKit retries) and logs; the lead is never silently dropped. (Task 2)

---

### Task 1: qa-voice scaffold + `POST /api/voice/token`

**Files:**
- Create: `/root/qa-voice/app.py`, `/root/qa-voice/voice_token.py`, `/root/qa-voice/requirements.txt`
- Test: `/root/qa-voice/tests/test_token.py`

**Interfaces:**
- Produces: `create_app()` (Flask factory); `mint_token(body: dict) -> tuple[dict, int]` returning `({"server_url","participant_token"}, 201)`.

- [ ] **Step 1: Write failing tests** `test_token.py`:
  - `test_token_201_has_server_url_and_jwt` — POST `/api/voice/token` `{}` → 201, JSON has `server_url == "wss://quantum-aether-voice-lszs79zf.livekit.cloud"` and a non-empty `participant_token`.
  - `test_token_dispatches_agent_with_metadata` — decode the JWT (test key) → contains the room-config agent dispatch for `customer-support-11b8` and metadata with `customer_name`/`customer_country`.
  - `test_token_cors_preflight_allowed_origin` — `OPTIONS` with `Origin: https://ather-quantum.com` → `Access-Control-Allow-Origin` echoes it; a foreign origin → absent.
  - `test_token_rate_limited` — 11th POST from one IP within the window → `429`.
  - `test_token_503_when_keys_missing` — unset keys → `503`, body mentions config, no traceback.
- [ ] **Step 2: Run tests, verify they fail** (`cd /root/qa-voice && .venv/bin/python -m pytest -q`). Expected: import/404 failures.
- [ ] **Step 3: Implement** `mint_token` in `voice_token.py` using `livekit.api.AccessToken` with `LIVEKIT_API_KEY/SECRET` from env, `VideoGrants(room_join=True, room=room)`, `with_room_config(RoomConfiguration(agents=[RoomAgentDispatch(agent_name="customer-support-11b8", metadata=json.dumps({...}))]))`, TTL 10 min; `create_app()` wires the route, an in-memory per-IP limiter (10/hour), a CORS after_request for the two origins, and a 503 guard when keys are unset.
- [ ] **Step 4: Run tests, verify pass.**
- [ ] **Step 5: Commit** (`feat(qa-voice): token endpoint`), repo `/root/qa-voice`.

### Task 2: `POST /api/voice/summary` + bridge forward

**Files:** Create `/root/qa-voice/voice_summary.py`; Test `/root/qa-voice/tests/test_summary.py`
**Interfaces:**
- Consumes: `create_app()` (Task 1).
- Produces: `parse_summary(payload: dict) -> dict` → `{name,company,email,phone,need,summary,source,call_time}`; route posts it to `MAIN_BASE_URL + "/api/internal/voice-lead"` with header `X-Bridge-Secret`.

- [ ] **Step 1: Write failing tests:**
  - `test_summary_401_without_secret` — no/wrong `X-Voice-Secret` → 401, bridge not called.
  - `test_summary_forwards_lead` — valid secret + web payload → calls bridge once with parsed fields, `source=web`, returns 200 (bridge mocked).
  - `test_summary_phone_payload_no_page_fields` — payload lacking page fields → `source=phone`, still forwarded.
  - `test_summary_bridge_failure_returns_5xx` — bridge mock raises/500 → endpoint returns 5xx and logs; no silent success.
- [ ] **Step 2: Run, verify fail.**
- [ ] **Step 3: Implement** secret check against `QA_VOICE_SUMMARY_SECRET`; `parse_summary` tolerant of missing fields; `source` from an explicit field or inferred (phone number present / no page context → `phone`, else `web`); forward via `requests.post` with `X-Bridge-Secret=QA_BRIDGE_SECRET`; log the first raw payload once at INFO.
- [ ] **Step 4: Run, verify pass.**
- [ ] **Step 5: Commit** (`feat(qa-voice): summary webhook + bridge forward`).

### Task 3: Main app bridge `POST /api/internal/voice-lead` + `voice_leads` table + email

**Files:** Modify `sales_db.py` (migration + `create_voice_lead`), `quantum_saas_app.py` (route); Test `tests/test_voice_lead_bridge.py`
**Interfaces:**
- Produces: `sales_db.create_voice_lead(conn, name, company, email, phone, need, summary, source, call_time)`; route `POST /api/internal/voice-lead` guarded by `X-Bridge-Secret == QA_BRIDGE_SECRET`.

- [ ] **Step 1: Write failing tests:**
  - `test_voice_lead_requires_bridge_secret` — missing/wrong header → 401, no row.
  - `test_voice_lead_inserts_row_and_emails` — valid → one `voice_leads` row with `source`, and `mailer.send` called to `contact@mail.ather-quantum.com` (mailer stubbed).
  - `test_voice_lead_table_migration` — `initialize()` on a fresh DB creates `voice_leads`.
- [ ] **Step 2: Run, verify fail.**
- [ ] **Step 3: Implement** — add `voice_leads` table in the existing `_migrate`/`_schema_version` pattern (columns: id, name, company, email, phone, need, summary, source, call_time, created_at); `create_voice_lead`; the route reads JSON, checks the bridge secret, inserts, and emails a short notice via `current_app.extensions["mailer"]`. No CORS (internal only; bound to localhost via Caddy not routing it publicly).
- [ ] **Step 4: Run, verify pass.**
- [ ] **Step 5: Commit** (`feat: voice-call lead bridge endpoint + voice_leads table`).

### Task 4: `/call` page (ar/en/de) on qa-voice

**Files:** Create `/root/qa-voice/templates/call.html`, `/root/qa-voice/static/livekit-client.umd.min.js` (vendored 2.25.0), route in `app.py`; Test `tests/test_call_page.py`
**Interfaces:** Consumes `create_app()`. Route `GET /call?lang=&domain=&#n=&c=`.

- [ ] **Step 1: Write failing tests:**
  - `test_call_page_200_three_langs` — `/call?lang=ar|en|de` → 200.
  - `test_call_page_uses_our_token_endpoint` — body contains `TokenSource.endpoint("/api/voice/token")` and NOT `developmentTokenServer`.
  - `test_call_page_selfhosted_client` — references `/static/livekit-client.umd.min.js`, not a CDN URL.
  - `test_call_page_privacy_line` — contains the new privacy sentence in the requested language.
  - `test_call_page_csp` — response CSP `connect-src` includes `wss://quantum-aether-voice-lszs79zf.livekit.cloud`; `Permissions-Policy` allows `microphone=(self)`.
- [ ] **Step 2: Run, verify fail.**
- [ ] **Step 3: Implement** — port `qa-call/index.html`: replace the dev token server with `LK.TokenSource.endpoint("/api/voice/token")`, keep the 4-min cap + agent-leave disconnect + `#n`/`#c`, add en/de copy and the new privacy line, self-host the UMD, set the CSP + Permissions-Policy in an after_request. Vendor the JS: `curl -o static/livekit-client.umd.min.js https://cdn.jsdelivr.net/npm/livekit-client@2.25.0/dist/livekit-client.umd.min.js` (download step; file committed).
- [ ] **Step 4: Run, verify pass.**
- [ ] **Step 5: Commit** (`feat(qa-voice): 3-language /call page, self-hosted client`).

### Task 5: Privacy-policy line in the main app

**Files:** Modify the privacy policy template/source; Test `tests/test_privacy_voice_line.py`
- [ ] **Step 1: Failing test** — privacy policy page contains the written-summary sentence in ar/en/de.
- [ ] **Step 2: Run, verify fail.**
- [ ] **Step 3: Implement** the sentence in the existing privacy policy i18n.
- [ ] **Step 4: Run, verify pass.**
- [ ] **Step 5: Commit** (`docs: disclose written call summaries in privacy policy`).

### Task 6: Deploy infra (manual verification, no unit tests)

**Files:** Create `/etc/systemd/system/qa-voice.service`; modify `/etc/caddy/Caddyfile`; add secrets to `/etc/quantum_saas.env`.
- [ ] **Step 1:** Generate `QA_VOICE_SUMMARY_SECRET` + `QA_BRIDGE_SECRET` (`openssl rand -hex 32`) and append to `/etc/quantum_saas.env` (confirm `LIVEKIT_API_KEY/SECRET` present first; abort with a clear message if not).
- [ ] **Step 2:** Create qa-voice venv, `pip install -r requirements.txt` (Flask, gunicorn, livekit-api, requests, pytest).
- [ ] **Step 3:** Write `qa-voice.service` (gunicorn `127.0.0.1:8010`, `EnvironmentFile=/etc/quantum_saas.env`, `User=quantum`, `MAIN_BASE_URL=http://127.0.0.1:8000`); `systemctl enable --now qa-voice`.
- [ ] **Step 4:** Back up the Caddyfile; add a `handle` for `/call` and `/api/voice/*` → `reverse_proxy 127.0.0.1:8010` **before** the catch-all; `caddy validate --config /etc/caddy/Caddyfile`; on success `systemctl reload caddy` (never restart). Keep `/api/internal/*` NOT routed to qa-voice.
- [ ] **Step 5:** Deploy the main-app changes (Tasks 3, 5) to `/var/www/quantum_saas` (changed files only) and restart `quantum_saas.service`.
- [ ] **Step 6: Verify & report** — `curl -s -o/dev/null -w '%{http_code}' -XPOST https://ather-quantum.com/api/voice/token` → 201 with `server_url`; `GET /call` → 200; `systemctl is-active qa-voice caddy quantum_saas`; then report to owner the live `/call` URL, the token curl result, and how to read `QA_VOICE_SUMMARY_SECRET` from the server; capture the first real summary payload after the owner's test call.

## Notes for executor
- Phase 2 (`/api/voice/context`, caller-scan + account metadata) is a separate later plan; do not build it here.
- `/api/internal/voice-lead` must stay internal: Caddy routes only `/call` + `/api/voice/*` to qa-voice, so `/api/internal/*` remains served by the main app on localhost and is reachable only server-to-server.
