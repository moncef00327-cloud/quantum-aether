import os
import tempfile
import unittest
from unittest.mock import patch

from werkzeug.routing import Rule

import quantum_saas_app as app_module


class PosthogPrivacyTests(unittest.TestCase):
    def test_request_context_only_contains_route_template_and_method(self):
        with tempfile.TemporaryDirectory() as data_dir:
            app = app_module.create_app({"TESTING": True, "DATA_DIR": data_dir})
            with app.test_request_context("/monitor/sample-private-token") as context:
                context.request.url_rule = Rule("/monitor/<token>")
                self.assertEqual(app_module._PosthogRouteIntegration._request_properties(context.request),
                                 {"$request_method": "GET", "$request_route": "/monitor/<token>"})

    def test_identity_excludes_email_and_logs_require_opt_in(self):
        with tempfile.TemporaryDirectory() as data_dir, patch.object(app_module, "Posthog") as sdk, \
                patch.object(app_module, "_configure_posthog_logs") as exporter, \
                patch.object(app_module, "identify_context") as identify:
            config = {"TESTING": True, "DATA_DIR": data_dir, "POSTHOG_PROJECT_TOKEN": "test",
                      "POSTHOG_HOST": "https://example.invalid"}
            with patch.dict(os.environ, {"POSTHOG_LOGS_ENABLED": "0"}):
                app = app_module.create_app(config)
            exporter.assert_not_called()
            self.assertIsNone(app.extensions["posthog_logs"])
            with app.app_context():
                app_module._identify_monitor_account(
                    {"id": 7, "plan": "test", "email": "private@example.invalid"}, update_person_properties=True)
            identify.assert_called_once_with("7")
            sdk.return_value.set.assert_called_once_with(distinct_id="7", properties={"monitoring_plan": "test"})
            with patch.dict(os.environ, {"POSTHOG_LOGS_ENABLED": "1"}):
                enabled = app_module.create_app(config)
            exporter.assert_called_once_with(enabled, "test", "https://example.invalid")
