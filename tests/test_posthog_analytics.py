"""Tests for privacy-first, server-side PostHog instrumentation in quantum_saas_app."""
import tempfile
import unittest
from unittest.mock import Mock

import quantum_saas_app as qsa


class PostHogAnalyticsTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.app = qsa.create_app(
            overrides={
                "TESTING": True,
                "DB_PATH": f"{self.tmp.name}/test.db",
                "DATA_DIR": self.tmp.name,
                "POSTHOG_PROJECT_TOKEN": "phc_test_token_123",
            }
        )

    def tearDown(self):
        self.tmp.cleanup()

    def test_disabled_during_testing_and_defaults_to_eu_host(self):
        self.assertIsNone(self.app.extensions["posthog"])
        self.assertEqual(self.app.config["POSTHOG_HOST"], "https://eu.i.posthog.com")

    def test_capture_skips_testing_and_forwards_real_events(self):
        mock_ph = Mock()
        self.app.extensions["posthog"] = mock_ph
        with self.app.test_request_context("/"):
            # Still skipped while TESTING=True
            qsa.capture_posthog("scan_completed", {"grade": "A"}, is_test=False)
            mock_ph.capture.assert_not_called()

            # Non-test capture fires cleanly when TESTING=False
            self.app.config["TESTING"] = False
            try:
                qsa.capture_posthog("scan_completed", {"grade": "A"}, is_test=True)
                mock_ph.capture.assert_not_called()

                qsa.capture_posthog("scan_completed", {"grade": "A"}, is_test=False)
                mock_ph.capture.assert_called_once_with("scan_completed", properties={"grade": "A"})
            finally:
                self.app.config["TESTING"] = True

    def test_identify_monitor_account_never_sends_email_pii(self):
        mock_ph = Mock()
        self.app.extensions["posthog"] = mock_ph
        self.app.config["TESTING"] = False
        try:
            with self.app.test_request_context("/monitoring"):
                qsa._identify_monitor_account(
                    {"id": "acc_123", "email": "ceo@example.at", "plan": "starter"},
                    update_person_properties=True,
                )
            mock_ph.set.assert_called_once()
            _, kwargs = mock_ph.set.call_args
            self.assertEqual(kwargs["distinct_id"], "acc_123")
            self.assertEqual(kwargs["properties"], {"monitoring_plan": "starter"})
            self.assertNotIn("email", kwargs["properties"])
        finally:
            self.app.config["TESTING"] = True


    def test_route_integration_redacts_access_tokens_from_urls(self):
        from werkzeug.routing import Rule

        if qsa._PosthogRouteIntegration is None:
            self.skipTest("posthog SDK not installed")
        with self.app.test_request_context("/monitor/secret-customer-token-xyz") as ctx:
            ctx.request.url_rule = Rule("/monitor/<token>")
            props = qsa._PosthogRouteIntegration._request_properties(ctx.request)
        self.assertEqual(props, {"$request_method": "GET", "$request_route": "/monitor/<token>"})
        self.assertNotIn("secret-customer-token-xyz", str(props))


if __name__ == "__main__":
    unittest.main()
