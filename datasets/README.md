# Quantum Aether — Open Post-Quantum TLS (ML-KEM / X25519MLKEM768) Datasets

Independent, reproducible wire-level measurements of hybrid post-quantum TLS key exchange (`X25519MLKEM768`, NIST FIPS 203 ML-KEM-768) across global websites, European & Arab/Gulf banks, and live Remote MCP / A2A AI agent servers.

- **Observatory & Free Live Scanner:** [https://ather-quantum.com/tools/post-quantum-tls-checker](https://ather-quantum.com/tools/post-quantum-tls-checker)
- **Weekly Adoption Tracker:** [https://ather-quantum.com/adoption](https://ather-quantum.com/adoption) ([CSV](https://ather-quantum.com/adoption.csv) · [JSON](https://ather-quantum.com/adoption.json))
- **Arab & Gulf Banks Study (SAMA / GCC):** [https://ather-quantum.com/banks/arab-banks-2026-11](https://ather-quantum.com/banks/arab-banks-2026-11) · [SAMA & Gulf Banks PQC Guide](https://ather-quantum.com/guides/gulf-banks-post-quantum-cryptography-requirements)
- **Remote MCP & AI Agent PQ-TLS Index:** [https://ather-quantum.com/mcp-index](https://ather-quantum.com/mcp-index) ([JSON API](https://ather-quantum.com/api/v1/mcp-index))
- **Offline Ed25519 Signed Receipts (JWKS):** [https://ather-quantum.com/.well-known/jwks.json](https://ather-quantum.com/.well-known/jwks.json)
- **License:** CC BY 4.0 (attribution to **Quantum Aether — ather-quantum.com**)

---

## Latest Snapshot (2026-W49 · Updated 2026-12-03)

### 1. Public Websites & Sector Adoption (`top1000-pqc-latest.csv`)
- **Total reachable domains measured:** **9278**
- **Hybrid Post-Quantum (`X25519MLKEM768`) observed:** **5687 (61.3%)**
- **Classical TLS only (Harvest-Now, Decrypt-Later exposed):** **3591 (38.7%)**

| Sector | Reachable Domains | Hybrid PQ (`X25519MLKEM768`) | Adoption % |
|---|---:|---:|---:|
| `global-top-1000` | 7300 | 4424 | **60.6%** |
| `government-worldwide` | 326 | 139 | **42.6%** |
| `cloud-security` | 189 | 146 | **77.2%** |
| `government-gcc` | 120 | 55 | **45.8%** |
| `banks-mena` | 117 | 50 | **42.7%** |
| `enterprise-saas-b2b` | 106 | 78 | **73.6%** |
| `banks-americas-apac` | 106 | 90 | **84.9%** |
| `banks-europe` | 99 | 73 | **73.7%** |
| `cyber-agencies-worldwide` | 97 | 62 | **63.9%** |
| `quantum-research-universities` | 82 | 50 | **61.0%** |
| `finance-worldwide` | 76 | 45 | **59.2%** |
| `companies-dach` | 69 | 55 | **79.7%** |

### 2. Remote MCP & A2A AI Agent Servers (`mcp-index-latest.json`)
- **Remote MCP servers measured:** **158** — **132 (83.5%)** negotiate hybrid `X25519MLKEM768`, **26** (**22** classical TLS 1.3 + **4** TLS 1.2) remain classical-only.
- **Public A2A agent endpoints measured:** **187** — **163 (87.2%)** hybrid PQ, **24** classical only.

---

## ملخص عربي (مرصد الأثير الكمومي — التشفير ما بعد الكم)
يوفّر مرصد **Quantum Aether (الأثير الكمومي)** بيانات قياس مفتوحة ومستقلة لدعم تبادل المفاتيح الهجين المقاوم للحوسبة الكمومية (`X25519MLKEM768`) عبر أكبر المواقع العالمية، والبنوك العربية والخليجية (تعميم ساما SAMA)، والبنوك الأوروبية (DACH / NIS2 / DORA / NISG 2026)، وخوادم وكلاء الذكاء الاصطناعي (MCP وA2A)، مع إيصالات موقّعة رقمياً بـ `Ed25519` قابلة للتحقق دون اتصال.

- فاحص TLS الفوري المجاني بالعربية: https://ather-quantum.com/tools/post-quantum-tls-checker?lang=ar
- دراسة البنوك العربية والخليجية: https://ather-quantum.com/banks/arab-banks-2026-11?lang=ar
- دليل متطلبات ساما وبنوك الخليج: https://ather-quantum.com/guides/gulf-banks-post-quantum-cryptography-requirements?lang=ar

---

## Citation
```text
Quantum Aether Observatory (2026-W49). Post-Quantum TLS (X25519MLKEM768) Adoption & MCP/A2A Security Dataset.
https://ather-quantum.com/adoption — Offline-verifiable Ed25519 receipts via https://ather-quantum.com/.well-known/jwks.json
```
