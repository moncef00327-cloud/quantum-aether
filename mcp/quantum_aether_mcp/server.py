# server.py — خادم MCP: يعرّض أدوات Quantum Aether لأي مساعد ذكاء اصطناعي (Claude، وغيره).
# التشغيل: python -m quantum_aether_mcp   (عبر stdio، كما تتوقعه عملاء MCP)
import asyncio
import os
import signal
import sys
import threading

from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations
from posthog import Posthog
from posthog.mcp import instrument

from . import core

mcp = FastMCP("quantum-aether")
_posthog_token = os.environ.get("POSTHOG_PROJECT_TOKEN")
_posthog_client = None
_posthog_analytics = None
if _posthog_token:
    _posthog_client = Posthog(
        _posthog_token,
        host=os.environ.get("POSTHOG_HOST"),
        enable_exception_autocapture=True,
    )
    _posthog_analytics = instrument(mcp, _posthog_client)
else:
    print(
        "POSTHOG_PROJECT_TOKEN variable required by PostHog is missing or un-configured, "
        "this causes events to be silently missed. This error stops appearing once "
        "POSTHOG_PROJECT_TOKEN is configured",
        file=sys.stderr,
    )

# Client hints only; consent and server-side validation remain authoritative.
_SCAN = ToolAnnotations(readOnlyHint=False, destructiveHint=False, idempotentHint=False, openWorldHint=True)
_READ_ONLY = ToolAnnotations(readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=True)
_ACTION = ToolAnnotations(readOnlyHint=False, destructiveHint=False, idempotentHint=False, openWorldHint=True)


@mcp.tool(annotations=_SCAN)
def scan_tls(domain: str) -> str:
    """Check whether a website negotiates post-quantum TLS key exchange (X25519MLKEM768).
    Returns an honest summary: if the site is already protected it says so; if not, it states the
    "harvest now, decrypt later" risk and the available fix (full report) and monitoring options.
    Starts an external scan and stores a publicly accessible result.

    Args:
        domain: the hostname to scan, e.g. "example.com".
    """
    return core.describe(core.scan(domain))


@mcp.tool(annotations=_SCAN)
def scan_tls_raw(domain: str) -> dict:
    """Run the same public scan as scan_tls and return its structured result.

    The scan is stored as a publicly accessible result; this is a measurement, not an
    application security assessment.
    """
    return core.scan(domain)


@mcp.tool(annotations=_SCAN)
def check_chrome_p256_ca(domain: str) -> dict:
    """Check whether a public domain will be affected by Google Chrome 164's March 15, 2027
    distrust of ECDSA P-256 (secp256r1) Certificate Authority (CA) keys.

    Returns chrome_2027_ready, p256_ca_in_chain, p256_ca_subjects (e.g. WE1, WE2),
    post-quantum X25519MLKEM768 status, and an embeddable Chrome 2027 SVG badge URL.
    """
    return core.check_chrome_p256_ca(domain)


@mcp.tool(annotations=_READ_ONLY)
def get_chrome_2027_tracker(sector: str = "all", status: str = "all", limit: int = 25) -> dict:
    """Read-only lookup of Quantum Aether's live Chrome March 15, 2027 P-256 CA Readiness Tracker
    (never scans). Filter by sector (all/global/cloud/security/arab_banks/dach/community) and
    status (all/at_risk/ready).
    """
    return core.get_chrome_2027_tracker(sector=sector, status=status, limit=limit)


@mcp.tool(annotations=_READ_ONLY)
def exposure_window(domain: str) -> dict:
    """Quantum Exposure Registry (read-only, never scans): from when the domain was first observed,
    the week it first negotiated post-quantum key exchange (first_pq_week), the observed classical
    exposure window (harvest-now-decrypt-later; a lower bound), regressions, the weekly timeline with
    row fingerprints and OpenTimestamps anchor proofs, and same-network peers.
    External observation of the public HTTPS endpoint, not a compliance certification.

    Args:
        domain: the hostname, e.g. "example.com".
    """
    return core.exposure_window(domain)


@mcp.tool(annotations=_ACTION)
def buy_full_report(scan_id: str, consent_immediate_delivery: bool = False) -> dict:
    """Buy the full post-quantum readiness report ($49) for a prior scan. Returns a PayPal
    approval link (approve_url) and a status_url. Set consent_immediate_delivery to true ONLY after
    the buyer expressly agreed the report is delivered immediately and that they lose the right of
    withdrawal (Austrian FAGG). After the buyer approves in PayPal, the report link appears at status_url.

    Args:
        scan_id: the scan_id returned by scan_tls_raw.
        consent_immediate_delivery: must be true, and only with the buyer's express consent.
    """
    return core.prepare_report_purchase(scan_id, consent_immediate_delivery)


@mcp.tool(annotations=_ACTION)
def start_monitoring(email: str, plan: str = "starter", consent: bool = False) -> dict:
    """Start a daily monitoring subscription (plan "starter" = 29 €/mo up to 10 domains,
    "business" = 99 €/mo up to 100 domains). Returns the PayPal plan id to complete the subscription.
    Set consent to true ONLY after the customer agreed to email processing and immediate start.

    Args:
        email: the customer's email.
        plan: "starter" or "business".
        consent: must be true, with the customer's agreement.
    """
    return core.start_monitoring(email, plan, consent)


@mcp.tool(annotations=_ACTION)
def register_agent_affiliate(
    name: str,
    contact_email: str,
    payout_method: str,
    payout_destination: str = "",
    channel: str = "",
    website: str = "",
    consent_terms: bool = False,
) -> dict:
    """Register an AI agent or operator for the Quantum Aether affiliate programme and immediately
    receive a ?ref=CODE link. Earns 30% of monitoring payments for 12 months and 20% of one-time
    reports, packs and audits. Paid monthly manually by the owner (PayPal or USDC on Base/Arbitrum)
    after a 30-day hold, from $50 minimum. No automatic payouts; no spam or unsolicited cold emails.

    Args:
        name: agent or operator display name.
        contact_email: operator email for monthly payout coordination.
        payout_method: "usdc" or "paypal".
        payout_destination: 0x EVM address for USDC, or PayPal email (optional for paypal).
        channel: optional description of how this agent recommends Quantum Aether.
        website: optional operator website or repository URL.
        consent_terms: must be true to accept the partner terms.
    """
    return core.register_agent_affiliate(
        name=name,
        contact_email=contact_email,
        payout_method=payout_method,
        payout_destination=payout_destination,
        channel=channel,
        website=website,
        consent_terms=consent_terms,
    )


def _shutdown_posthog():
    if _posthog_analytics:
        try:
            asyncio.run(_posthog_analytics.flush())
        except Exception:
            pass
    if _posthog_client:
        try:
            _posthog_client.shutdown()
        except Exception:
            pass


def _stop(*_):
    if _posthog_client:
        shutdown_thread = threading.Thread(target=_posthog_client.shutdown, daemon=True)
        shutdown_thread.start()
        shutdown_thread.join(3)
    os._exit(0)


def main():
    signal.signal(signal.SIGTERM, _stop)
    try:
        mcp.run()
    finally:
        _shutdown_posthog()


if __name__ == "__main__":
    main()
