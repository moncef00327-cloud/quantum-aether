# PCI DSS evidence angle for Chris Bryant / OPMC

## Claim wording

Use: “We produce a signed cryptographic inventory artifact that can be verified offline. It can support an assessor's review of the observed public TLS endpoint.”

Do not say that Quantum Aether “achieves PCI,” “makes a merchant PCI compliant,” or that a CBOM by itself fulfills PCI DSS. Applicability and validation scope depend on the merchant's card-data/payment flow and assessor/acquirer requirements.

PCI DSS v4.0.1 Requirement 4.2.1.1 asks for an inventory of the entity's trusted keys and certificates used to protect PAN during transmission. Requirement 12.3.3 asks for the cipher suites and protocols in use to be documented and reviewed at least every 12 months, including purpose and where used, active monitoring of continued viability, and a documented plan for anticipated cryptographic vulnerabilities. The PCI SSC made the future-dated requirements effective for assessments from 31 March 2025.

Quantum Aether's signed bundle is a point-in-time observation of a public hostname/port 443 TLS handshake, with a CycloneDX 1.6 CBOM and Ed25519 signatures that can be verified offline. It is useful supporting evidence for that observed endpoint; it does not inventory every internal or cardholder-data environment asset, establish PAN scope, provide the merchant's annual review, monitor trends for them, or create their cryptographic transition plan.

## Chris Bryant / OPMC context

Public OPMC material identifies Chris Bryant as a director and describes OPMC's WooCommerce payment-gateway plugins and thousands of plugin subscribers. This gives a plausible channel introduction to merchants already receiving payment-related plugins. Do not assume every WooCommerce store is in PCI DSS scope; payment architecture matters.

## Suggested English opener (draft only)

“OPMC already supports WooCommerce merchants through payment-related plugins. We produce a signed, offline-verifiable inventory of what a public TLS endpoint actually negotiates, with a CycloneDX CBOM and measurement evidence. It may help merchants document part of their cryptographic inventory for PCI DSS review, without claiming to establish PCI compliance. Would you be open to reviewing one sample bundle and telling me whether it would be useful to your plugin customers?”

No email has been sent from this note. Follow the session's send-authorization rule before outreach.

## Sources checked

- PCI SSC v4.0.1 announcement and date: https://blog.pcisecuritystandards.org/just-published-pci-dss-v4-0-1
- PCI SSC document library: https://www.pcisecuritystandards.org/document_library/
- Official PCI DSS v4.0.1 SAQ D Merchant excerpt for 12.3.3: https://treasurer.nebraska.gov/tm/pci-dss/documents/PCI_DSS_v4_0_1_SAQ_D_Merchant.pdf
- OPMC WooCommerce plugin experience: https://opmc.com.au/services/integration-plugins-api-web-development/opmc-plugin-experience/
- OPMC/Chris Bryant WooCommerce plugin development: https://opmc.com.au/2018/10/29/sort-things-opmc-plugin-development-woocommerce-ask/
