"""Unit and AppTest coverage for Swing Lab Stripe Billing & Free/Pro Paywall."""
from __future__ import annotations

import os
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
        bad = BL.verify_checkout_session("not_a_stripe_id", "sk_test_123")
        self.assertFalse(bad["ok"])

        fake_paid = {
            "id": "cs_test_abc123",
            "status": "complete",
            "payment_status": "paid",
            "customer": "cus_123",
            "customer_details": {"email": "golfer@example.com"},
        }
        with patch.object(BL, "_stripe_get", return_value=fake_paid):
            res = BL.verify_checkout_session("cs_test_abc123", "sk_test_123")
            self.assertTrue(res["ok"])
            self.assertEqual(res["email"], "golfer@example.com")

    def test_check_active_subscription_by_email_mocked(self) -> None:
        def fake_get(path: str, secret_key: str, params=None):
            if path == "/customers":
                return {"data": [{"id": "cus_999"}]}
            if path == "/subscriptions":
                return {"data": [{"id": "sub_123", "status": "active"}]}
            return {"data": []}

        with patch.object(BL, "_stripe_get", side_effect=fake_get):
            res = BL.check_active_subscription_by_email("Golfer@Example.com", "sk_test_123")
            self.assertTrue(res["active"])
            self.assertEqual(res["email"], "golfer@example.com")
            self.assertEqual(res["status"], "active")

    def test_app_renders_with_billing_enabled_in_sandbox(self) -> None:
        with patch.dict(
            os.environ,
            {
                "APP_PASSWORD": "",
                "STRIPE_SECRET_KEY": "sk_test_mock_only",
                "STRIPE_MONTHLY_LINK": "https://buy.stripe.com/test_monthly",
                "STRIPE_ANNUAL_LINK": "https://buy.stripe.com/test_annual",
                "PRO_VIP_CODES": "VIPGOLF",
            },
            clear=False,
        ):
            at = AppTest.from_file(str(REPO_ROOT / "swing_lab_app.py"), default_timeout=20)
            at.run()
            self.assertFalse(at.exception, f"App raised exception: {at.exception}")
            self.assertEqual(len(at.tabs), 5)


if __name__ == "__main__":
    unittest.main()
