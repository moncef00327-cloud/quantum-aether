"""The one-time $49 report PayPal checkout (static/checkout.js) must expose the same funnel stages
as the subscription checkout (static/subscribe.js): render -> click -> approve / cancel / error.

Until 2026-12-08 checkout.js fired only "checkout_started", so for the highest-interest paid offer
(the $49 report) we could see a buyer start but never whether the PayPal button failed to render,
was clicked, approved, cancelled, or errored — the exact stage where buyers leak was invisible.
These names are already in the /api/ev allowlist (added 2026-12-05 for subscriptions); this guards
the one-time funnel against silently losing the same visibility again."""
import os
import unittest

import analytics_db

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class PaymentFunnelInstrumentationTests(unittest.TestCase):
    PAYPAL_STAGES = ("paypal_render", "paypal_click", "paypal_approve", "paypal_cancel", "paypal_error")

    def test_paypal_stage_names_are_allowlisted(self):
        for name in self.PAYPAL_STAGES:
            self.assertIn(name, analytics_db.EVENT_NAMES)

    def test_one_time_report_checkout_tracks_full_paypal_lifecycle(self):
        with open(os.path.join(ROOT, "static", "checkout.js"), encoding="utf-8") as fh:
            js = fh.read()
        for name in self.PAYPAL_STAGES:
            self.assertIn(f'"{name}"', js, f"checkout.js does not track {name}")


if __name__ == "__main__":
    unittest.main()
