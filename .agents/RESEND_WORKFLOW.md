# Resend workflow for this workspace

- Resend is configured locally in `/etc/quantum_saas.env`; check that file before assuming credentials are unavailable or trying SSH.
- Required settings: `RESEND_API_KEY` and `QS_MAIL_FROM`; optional reply address: `QS_REPLY_TO`.
- Never print, log, or copy secret values. Read them only inside the sending process.
- Send via `https://api.resend.com/emails` with the configured sender, recipient, subject, and body. Report success only when Resend accepts the request; retain its message ID.
- Do not ask the user to retrieve credentials from another device when the local configuration is present.
