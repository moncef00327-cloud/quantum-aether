# SDD ledger — plan: docs/superpowers/plans/2026-11-30-qa-voice-phase1.md

Spec: docs/superpowers/specs/2026-11-30-voice-agent-bridge-design.md (reachable)

## Pre-flight
- Task 2 consumes `create_app()` (Task 1) — same qa-voice app; OK.
- Task 4 consumes `create_app()` (Task 1) — same qa-voice app; OK.
- Task 2 → Task 3 bridge: Task 2 POSTs to `/api/internal/voice-lead` with header `X-Bridge-Secret`; Task 3 verifies `X-Bridge-Secret` == env `QA_BRIDGE_SECRET`. Contract consistent. Task 2 tests MOCK the bridge, so no build-order dependency.

## Setup rulings
- Ruling: execution order = qa-voice tasks (1,2,4) first, then main-app tasks (3,5), then deploy (6) — minimizes repo switching; Task 2 mocks the bridge so order-independent; cost if wrong: none.
- Ruling: isolation = branch `feat/qa-voice-phase1` for main-app changes (prod serves from /var/www, so repo tree is already non-prod; branch gives git isolation without a redundant worktree). qa-voice is its own new git repo. Cost if wrong: minimal.
- Ruling: main-app commits stage ONLY voice files; the 6 pre-existing uncommitted local mods (incl. quantum_saas_app.py) are preserved via stash/pop, as done earlier this session. Cost if wrong: could entangle owner WIP — mitigated by explicit stash + specific staging.
- STOP before Task 6: production side effects (live Caddy edit, /var/www deploy, service restart) and it needs real LIVEKIT_API_KEY/SECRET (not in /etc/quantum_saas.env yet). Pause for owner per executing-plans stop rules.

## Progress
Task 1: complete (qa-voice repo, tests: pytest tests/test_token.py → 5 passed)
Task 2: complete (qa-voice e555ed3..2502ff5, tests: pytest → 9 passed)
Task 4: complete (qa-voice 2502ff5..5f2f5eb, tests: pytest → 17 passed) [done before 3/5 per order ruling]
Ruling (Task 4): /call uses LK.TokenSource.endpoint and passes caller n/c/lang as query params on the endpoint URL; mint route reads customer_name/country from query too. Cost if wrong: if the client SDK strips the query, dispatch metadata lacks the caller name (call still connects); Phase 2 enriches server-side.
Task 3: complete (quantum-aether 8b90ff3..5ba46f1, tests: python -m unittest tests.test_voice_lead_bridge → OK 3). Ruling: qa-voice summary `source` (web/phone) stored as `voice_leads.channel`; the table itself marks voice-call leads. Cost if wrong: naming only.
Task 5: complete (quantum-aether ..8726d63, tests: unittest tests.test_privacy_voice_line → OK 3). Added legal.py section 8a (de+en); ar shows the binding German body.
Ruling (verification): run the FULL unittest suite once here (owner WIP stashed) before final review, not per main-app task — saves repeated 7-min runs; baseline is the 5 known pre-existing failures (test_content/test_monitor/test_packs/test_traffic_fixes_20261121/test_trial_email). Cost if wrong: a regression surfaces at the single full run instead of per-task.
Full suite (branch, owner WIP stashed): 979 tests, FAILED(failures=5) = exactly the pre-existing baseline; my 6 new tests pass; zero new failures from this branch.

## Final review (fresh opus reviewer) — no Critical; 2 Important fixed, minors deferred
Final: fixed #1 rate limiter keyed on Caddy loopback — ProxyFix(x_for=1) so it keys on forwarded client IP. Test test_token_rate_limit_is_per_forwarded_ip RED(10==15)→GREEN; qa-voice suite 18/18. Commit qa-voice b9ae694.
Final: fixed #2 voice-lead email went to QS_OWNER_EMAIL not D1's contact@mail.ather-quantum.com — route now uses contact_email_address(). Test test_voice_lead_inserts_row_and_emails RED→GREEN. Commit quantum-aether (fix).
Final: minor (deferred): secret compare uses != not hmac.compare_digest (qa-voice + bridge); low risk, 32-hex secrets over network; checked before any write/email.
Final: minor (deferred): log_first_payload logs the first summary payload (PII) once at INFO — intended per spec ("log the first raw payload to confirm"); no secret leak (secret is a header).
Final: minor (deferred): 503/errors consume rate-limit budget (dominated by #1, now fixed).
Final: minor (deferred): CSP connect-src adds *.livekit.cloud wildcards beyond the exact URL; still restricted to livekit.cloud — acceptable.
Final: Ruling: finding #7 (no-arg source.fetch() in call.html) left as-is — documented LiveKit pattern; verified at the owner's real test call (Task 6). Cost if wrong: the call page fails to fetch a token until the fetch call is adjusted; no server/data impact.

Task 6: complete (deploy). Secrets QA_VOICE_SUMMARY_SECRET + QA_BRIDGE_SECRET appended to /etc/quantum_saas.env (values never printed). qa-voice runtime at /var/www/qa-voice (quantum-owned, own venv), systemd qa-voice.service :8010 active. Caddy backed up (/etc/caddy/Caddyfile.bak.20261130-222406) + handle-routed /call + /api/voice/* -> :8010 (validate OK, reload, main app intact).
Ruling (Task 6): deployed qa-voice runtime to /var/www/qa-voice (NOT /root — quantum user can't read /root) as User=quantum, mirroring the main app. Cost if wrong: none observed.
Ruling (Task 6): live /var/www/quantum_saas_app.py is AHEAD of git — the owner's audit+partners WIP is deployed but uncommitted. Did NOT copy the file (would revert owner's live partners/audit code); surgically Edited the LIVE file to add ONLY the QA_BRIDGE_SECRET config line + /api/internal/voice-lead route. sales_db.py + legal.py copied (their live==main; diff was only my changes). Live backups at /var/www/quantum_saas/*.bak.20261130-222630. Verified owner partners code still present (grep=1), my additions present (grep=4), py_compile OK.
Verified live: services active (quantum_saas/qa-voice/caddy); /api/internal/voice-lead 401 w/o secret (no write); /api/voice/token 201; /call 200; /,/agents,/partners,/pricing,/datenschutz 200; privacy voice line live (de+en).
NOT done (owner's call — shared-branch push): did not push feat/qa-voice-phase1 to GitHub main, did not create/push the qa-voice GitHub repo. The live deploy is complete regardless.
