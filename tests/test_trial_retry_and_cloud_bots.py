"""2026-12-20 funnel fixes: the retry form keeps a consent already given; umlaut/Arabic domains pass the browser check;
page views from cloud/server networks count as bots (analytics only)."""
import gzip
import os
import re
import shutil
import subprocess
import tempfile
import time
import unittest

import analytics_db
import quantum_saas_app

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class FakeMailer:
    enabled = True

    def __init__(self):
        self.sent = []

    def send(self, to, subject, body, **_kw):
        self.sent.append((to, subject, body))
        return True


class TrialRetryConsentTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.orig_limit = quantum_saas_app.FREE_TRIAL_LIMIT
        quantum_saas_app.FREE_TRIAL_LIMIT = 0
        self.app = quantum_saas_app.create_app(
            {"TESTING": True, "DATA_DIR": self.tmp.name, "TRUSTED_PROXIES": 0, "OWNER_EMAIL": ""})
        self.app.extensions["mailer"] = FakeMailer()
        self.client = self.app.test_client()

    def tearDown(self):
        quantum_saas_app.FREE_TRIAL_LIMIT = self.orig_limit
        self.tmp.cleanup()

    @staticmethod
    def consent_box(html):
        m = re.search(r'<input type="checkbox" name="consent"[^>]*>', html)
        return m.group(0) if m else ""

    def test_bad_domain_retry_keeps_consent_ticked(self):
        r = self.client.post("/monitoring/trial?lang=en", data={
            "email": "a@gmail.com", "domain": "not a domain", "consent": "1"})
        self.assertEqual(r.status_code, 400)
        self.assertIn(" checked", self.consent_box(r.get_data(as_text=True)))

    def test_missing_consent_retry_stays_unticked(self):
        r = self.client.post("/monitoring/trial?lang=en", data={"email": "it@example.com", "domain": "example.com"})
        self.assertEqual(r.status_code, 400)
        box = self.consent_box(r.get_data(as_text=True))
        self.assertTrue(box)
        self.assertNotIn(" checked", box)

    def test_normal_form_consent_unticked(self):
        html = self.client.get("/monitoring?lang=en").get_data(as_text=True)
        self.assertNotIn(" checked", self.consent_box(html))

    def test_script_cache_key_bumped(self):
        html = self.client.get("/monitoring?lang=en").get_data(as_text=True)
        self.assertIn("trial-form.js?v=20261220-idn1", html)


class CloudBotTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        path = os.path.join(self.tmp, "asn.tsv.gz")
        with gzip.open(path, "wt") as f:
            f.write("35.80.0.0\t35.95.255.255\t16509\tUS\tAMAZON-02 - Amazon.com, Inc.\n")
            f.write("75.0.0.0\t75.15.255.255\t7018\tUS\tATT-INTERNET4 - AT&T Enterprises, LLC\n")
            f.write("88.198.0.0\t88.198.255.255\t24940\tDE\tHETZNER-AS Hetzner Online GmbH\n")
        self.orig = (analytics_db.ASN_DB_PATH, dict(analytics_db._cloud))
        analytics_db.ASN_DB_PATH = path
        analytics_db._cloud.update(starts=None, ends=None, loading=False)

    def tearDown(self):
        analytics_db.ASN_DB_PATH = self.orig[0]
        analytics_db._cloud.clear()
        analytics_db._cloud.update(self.orig[1])
        shutil.rmtree(self.tmp)

    def wait_loaded(self):
        analytics_db.is_cloud_ip("1.1.1.1")
        for _ in range(100):
            if analytics_db._cloud["starts"] is not None:
                return
            time.sleep(0.02)
        self.fail("cloud ranges did not load")

    def test_cloud_vs_consumer_networks(self):
        self.wait_loaded()
        iphone = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_5 like Mac OS X) AppleWebKit/605.1.15 Version/18.5 Mobile Safari/604.1"
        self.assertTrue(analytics_db.is_bot_request(iphone, "35.88.251.225"))   # AWS us-west-2
        self.assertTrue(analytics_db.is_bot_request(iphone, "88.198.10.1"))     # Hetzner
        self.assertFalse(analytics_db.is_bot_request(iphone, "75.7.26.51"))     # AT&T consumer
        self.assertFalse(analytics_db.is_bot_request(iphone, "2001:db8::1"))
        self.assertFalse(analytics_db.is_bot_request(iphone, ""))

    def test_missing_table_is_harmless(self):
        analytics_db.ASN_DB_PATH = os.path.join(self.tmp, "missing.gz")
        self.wait_loaded()
        self.assertFalse(analytics_db.is_cloud_ip("35.88.251.225"))


@unittest.skipUnless(shutil.which("node"), "node not installed")
class TrialFormIdnTests(unittest.TestCase):
    """Run the domain check of static/trial-form.js in node with a tiny fake DOM."""

    def run_check(self, value):
        js = r"""
const fs = require('fs');
const src = fs.readFileSync(process.env.TF_SRC, 'utf8');
let submitHandler = null, events = [];
const field = (name, val, type) => ({ name, value: val, type: type || 'text', checked: true,
  setAttribute(){}, removeAttribute(){}, getAttribute(){ return null; }, style: {}, focus(){},
  closest(){ return null; }, scrollIntoView(){}, parentNode: { querySelector(){ return null; } } });
const email = field('email', 'it@example.com', 'email'), domain = field('domain', process.env.TF_VAL),
      consent = field('consent', '1', 'checkbox');
const form = { getAttribute(a){ return a === 'action' ? '/monitoring/trial' : null; }, setAttribute(){},
  querySelector(sel){ if (sel.includes('email')) return email; if (sel.includes('domain')) return domain;
    if (sel.includes('consent')) return consent; return null; }, querySelectorAll(){ return []; } };
global.window = global; global.location = { search: '', pathname: '/' };
global.navigator = { sendBeacon(u, b){ events.push(String(b)); return true; } };
global.Blob = function(parts){ return parts.join(''); };
const loose = (base) => new Proxy(base, { get: (t, k) => (k in t ? t[k] : (typeof k === 'string' ? () => null : undefined)) });
global.document = loose({ documentElement: loose({ lang: 'en' }), head: loose({}), addEventListener(t, h){ if (t === 'submit') submitHandler = h; },
  querySelector(){ return null; }, querySelectorAll(){ return []; }, createElement(){ return field('x',''); },
  readyState: 'complete', cookie: '', body: loose({}) });
global.addEventListener = () => null;
global.setTimeout = () => 0;
try { new Function(src)(); } catch (e) { console.log('LOADERR ' + e.message); }
let prevented = false;
try { submitHandler({ target: form, preventDefault(){ prevented = true; } }); } catch (e) {}  // the error box needs a real DOM
console.log(JSON.stringify({ prevented, events, value: domain.value }));
"""
        env = dict(os.environ, TF_SRC=os.path.join(ROOT, "static", "trial-form.js"), TF_VAL=value)
        out = subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=20, env=env)
        return out.stdout.strip().splitlines()[-1] if out.stdout.strip() else out.stderr

    def test_idn_domains_pass(self):
        for value in ("müller.at", "موقع.السعودية", "firma.at.", "  WWW.Example.COM  "):
            res = self.run_check(value)
            self.assertIn('"prevented":false', res, f"{value!r}: {res}")

    def test_garbage_still_blocked(self):
        for value in ("not a domain", "nodot", "bad_domain!.com"):
            res = self.run_check(value)
            self.assertIn('"prevented":true', res, f"{value!r}: {res}")


if __name__ == "__main__":
    unittest.main()
