# NISG PQ-TLS follow-up campaign

## Rules from Omar

- Follow up only with targets whose fresh scan grade is **B**. Do not send to A-grade targets.
- Re-scan all targets before drafting/sending; port 443 TLS handshake only. Use the actual observed key-exchange result, never infer it.
- Latest timing instruction: 08:00 Europe/Vienna (supersedes the earlier 08:30–09:30 window). Send only to targets with a qualifying fresh B result.
- Do not repeat the original offer. Add one new, verified fact about that specific domain and make one small ask.
- Keep P-256 certificate facts separate from ML-KEM key-exchange facts; do not combine them in the same sentence.
- If no one replies after four days, send one final one-line follow-up only, then stop contacting them.
- For an English-speaking contact, translate the message to English.

## Target list

- authenta.at — Frau Rumpold
- netsystems.at — Herr Wretschko
- morebit.at — Herr Haslberger
- cloudschmiede.at — Herr Haidenschuster
- echo-intelligence.at — Dr. Ellmauthaler

## German draft

**Betreff:** Re: Ihre PQ-TLS-Prüfung, [domain]

Hallo [Frau Rumpold / Herr Wretschko / …],

ich melde mich nur einmal: Ich habe Ihren Host heute noch einmal gemessen.

[domain] verhandelt aktuell [X25519MLKEM768 / weiterhin klassisches X25519]. [Ein Satz: was das konkret bedeutet, z. B. welche Handshake-Familie das ist und was bis zur NISG-Registrierung zu tun bleibt.]

Wenn Sie den Einseiter dazu sehen wollen: eine Antwort mit "schicken" genügt. Wenn es für Sie nicht passt, sagen Sie es kurz, dann sind Sie bei mir raus.

Beste Grüße  
Omar Alsalloum  
Quantum Aether · ather-quantum.com

## NISG fact checked against official text

The official Austrian RIS text states that NISG 2026 takes effect nine months after promulgation, on the next first day of a month; it was promulgated on 23 December 2025, so it took effect on 1 October 2026. § 29(3) provides a three-month registration period from entry into force. Before using a calendar deadline in any message, re-check the currently applicable RIS text and avoid suggesting that TLS posture itself determines whether the organization is subject to registration.

Official sources: https://www.ris.bka.gv.at/GeltendeFassung.wxe?Abfrage=Bundesnormen&Gesetzesnummer=20013065
https://www.ris.bka.gv.at/Dokumente/Bundesnormen/NOR40273913/NOR40273913.html

## Live scans (2026-12-07, port 443)

All five returned grade A with TLS 1.3 and X25519MLKEM768. Scope: one location, one TLS handshake per public address; not a comprehensive assessment, and CDN edge may differ from origin.

| Domain | Grade | Key exchange | Scan |
|---|---:|---|---|
| authenta.at | A | X25519MLKEM768 | https://ather-quantum.com/scan/BI_ohqAqGi6U |
| netsystems.at | A | X25519MLKEM768 | https://ather-quantum.com/scan/iNR50oYKdSUg |
| morebit.at | A | X25519MLKEM768 | https://ather-quantum.com/scan/8GZj1iVOkMb9 |
| cloudschmiede.at | A | X25519MLKEM768 | https://ather-quantum.com/scan/rLdlaKrq0NIX |
| echo-intelligence.at | A | X25519MLKEM768 | https://ather-quantum.com/scan/yS-bZ4AWEIOJ |

No eligible B-grade recipients were found, so no follow-up was scheduled or sent.
