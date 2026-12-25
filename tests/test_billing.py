"""Unit and AppTest coverage for Swing Lab Stripe Billing, ?checkout=success & Billing Portal."""
from __future__ import annotations

import os
import re
import unittest
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

from lab import billing as BL

REPO_ROOT = Path(__file__).resolve().parent.parent


class TestBillingEngine(unittest.TestCase):
    def test_billing_disabled_by_default_without_stripe_env(self) -> None:
        with patch.dict(
            os.environ,
            {"STRIPE_SECRET_KEY": "", "STRIPE_MONTHLY_LINK": "", "STRIPE_ANNUAL_LINK": ""},
            clear=False,
        ):
            cfg = BL.load_billing_config(None)
            self.assertFalse(cfg.enabled)
            ok, msg = BL.can_run_ai_review(billing_enabled=cfg.enabled, is_pro=False, reviews_used=99)
            self.assertTrue(ok)
            self.assertEqual(msg, "")

    def test_free_limit_and_pro_cap_guardrails(self) -> None:
        self.assertEqual(BL.can_run_ai_review(billing_enabled=True, is_pro=False, reviews_used=0)[0], True)
        self.assertEqual(BL.can_run_ai_review(billing_enabled=True, is_pro=False, reviews_used=1)[0], True)
        ok, msg = BL.can_run_ai_review(billing_enabled=True, is_pro=False, reviews_used=2)
        self.assertFalse(ok)
        self.assertIn("Upgrade", msg)

        self.assertTrue(BL.can_run_ai_review(billing_enabled=True, is_pro=True, reviews_used=25)[0])
        ok_cap, msg_cap = BL.can_run_ai_review(billing_enabled=True, is_pro=True, reviews_used=30)
        self.assertFalse(ok_cap)
        self.assertIn("Fair-use", msg_cap)

    def test_vip_and_otp_verification(self) -> None:
        self.assertTrue(BL.verify_vip_code("MATES2027", ("MATES2027", "VIP01")))
        self.assertFalse(BL.verify_vip_code("WRONG", ("MATES2027",)))

        code, exp = BL.generate_otp_code()
        self.assertEqual(len(code), 6)
        self.assertTrue(BL.verify_otp_code(code, code, exp, now=exp - 10))
        self.assertFalse(BL.verify_otp_code(code, code, exp, now=exp + 1))
        self.assertFalse(BL.verify_otp_code("000000" if code != "000000" else "111111", code, exp, now=exp - 10))

    def test_verify_checkout_session_mocked(self) -> None:
        bad = BL.verify_checkout_session("not_a_stripe_id", "sk_test_mock")
        self.assertFalse(bad["ok"])

        fake_paid = {
            "id": "cs_test_abc123",
            "status": "complete",
            "payment_status": "paid",
            "mode": "subscription",
            "customer": "cus_123",
            "subscription": "sub_123",
            "customer_details": {"email": "golfer@example.com"},
        }
        with patch.object(BL, "_stripe_get", return_value=fake_paid):
            res = BL.verify_checkout_session("cs_test_abc123", "sk_test_mock")
            self.assertTrue(res["ok"])
            self.assertEqual(res["email"], "golfer@example.com")
            self.assertEqual(res["customer_id"], "cus_123")

    def test_check_active_or_trialing_subscription_only(self) -> None:
        def fake_trialing(path: str, secret_key: str, params=None):
            if path == "/customers":
                return {"data": [{"id": "cus_999"}]}
            if path == "/subscriptions":
                return {"data": [{"id": "sub_123", "status": "trialing"}]}
            return {"data": []}

        with patch.object(BL, "_stripe_get", side_effect=fake_trialing):
            res = BL.check_active_subscription_by_email("Golfer@Example.com", "sk_test_mock")
            self.assertTrue(res["active"])
            self.assertEqual(res["customer_id"], "cus_999")
            self.assertEqual(res["status"], "trialing")

        # Customer with only a one-time payment (zero subscriptions) must NOT unlock Pro
        def fake_onetime_only(path: str, secret_key: str, params=None):
            if path == "/customers":
                return {"data": [{"id": "cus_888"}]}
            if path == "/subscriptions":
                return {"data": []}
            return {"data": []}

        with patch.object(BL, "_stripe_get", side_effect=fake_onetime_only):
            res2 = BL.check_active_subscription_by_email("onetime@example.com", "sk_test_mock")
            self.assertFalse(res2["active"])

    def test_create_billing_portal_session_mocked(self) -> None:
        bad = BL.create_billing_portal_session("not_a_customer", BL.DEFAULT_APP_URL, "sk_test_mock")
        self.assertFalse(bad["ok"])

        with patch.object(
            BL,
            "_stripe_post",
            return_value={"id": "bps_123", "url": "https://billing.stripe.com/session/test_xyz"},
        ) as mocked_post:
            res = BL.create_billing_portal_session("cus_123", BL.DEFAULT_APP_URL, "sk_test_mock")
            self.assertTrue(res["ok"])
            self.assertEqual(res["url"], "https://billing.stripe.com/session/test_xyz")
            mocked_post.assert_called_once()

    def test_create_monthly_payment_link_with_card_fallback(self) -> None:
        calls: list[tuple[str, dict[str, str]]] = []

        def fake_post(path: str, secret_key: str, params=None):
            params = dict(params or {})
            calls.append((path, params))
            if path == "/products":
                return {"id": "prod_test_1"}
            if path == "/prices":
                return {"id": "price_test_1"}
            if path == "/payment_links":
                if "payment_method_types[1]" in params:
                    raise RuntimeError("Stripe API HTTP 400: link not enabled in sandbox")
                return {"id": "plink_test_1", "url": "https://buy.stripe.com/test_clean_recurring"}
            return {}

        with patch.object(BL, "_stripe_post", side_effect=fake_post):
            res = BL.create_monthly_payment_link("sk_test_mock")
            self.assertEqual(res["url"], "https://buy.stripe.com/test_clean_recurring")
            self.assertEqual(res["payment_method_types"], ["card"])
            price_params = [p for path, p in calls if path == "/prices"][0]
            self.assertEqual(price_params["currency"], "aud")
            self.assertEqual(price_params["unit_amount"], "800")
            self.assertEqual(price_params["recurring[interval]"], "month")
            link_params = [p for path, p in calls if path == "/payment_links"][-1]
            self.assertEqual(
                link_params["after_completion[redirect][url]"],
                "https://rusty-swing-lab-n5vxorvhs3jmbhmnj6mwax.streamlit.app/?checkout=success",
            )

    def test_app_renders_with_billing_enabled_and_checkout_success_banner(self) -> None:
        with patch.dict(
            os.environ,
            {
                "APP_PASSWORD": "",
                "STRIPE_SECRET_KEY": "sk_test_mock_only",
                "STRIPE_MONTHLY_LINK": "https://buy.stripe.com/test_monthly",
                "PRO_VIP_CODES": "VIPGOLF",
            },
            clear=False,
        ):
            at = AppTest.from_file(str(REPO_ROOT / "swing_lab_app.py"), default_timeout=20)
            at.query_params["checkout"] = "success"
            at.run()
            self.assertFalse(at.exception, f"App raised exception: {at.exception}")
            self.assertEqual(len(at.tabs), 5)
            success_msgs = [s.value for s in at.success]
            self.assertTrue(any("Swing Lab Pro" in m for m in success_msgs))

    def test_no_real_stripe_secret_keys_committed_in_repo(self) -> None:
        secret_pattern = re.compile(r"sk_(test|live)_[A-Za-z0-9]{20,}")
        for py_path in REPO_ROOT.rglob("*.py"):
            if ".venv" in py_path.parts or "__pycache__" in py_path.parts:
                continue
            text = py_path.read_text(encoding="utf-8", errors="ignore")
            self.assertIsNone(secret_pattern.search(text), f"Real Stripe secret key found in {py_path}")


if __name__ == "__main__":
    unittest.main()
