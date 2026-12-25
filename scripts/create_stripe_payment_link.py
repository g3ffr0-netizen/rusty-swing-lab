"""One-shot CLI helper to create Swing Lab's clean recurring A$8/mo Stripe Payment Link.

Reads STRIPE_SECRET_KEY from the environment or prompts securely (never writes or commits keys).
Usage (PowerShell):
    py -3.15 scripts/create_stripe_payment_link.py
"""
from __future__ import annotations

import getpass
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from lab.billing import create_monthly_payment_link


def main() -> int:
    secret_key = (os.environ.get("STRIPE_SECRET_KEY") or "").strip()
    if not secret_key:
        secret_key = getpass.getpass("Paste your Stripe Sandbox key (sk_test_..., input hidden): ").strip()
    if not secret_key:
        print("ERROR: No Stripe secret key provided.", file=sys.stderr)
        return 1

    result = create_monthly_payment_link(secret_key)
    print("\nCreated recurring Swing Lab Pro — Monthly (A$8.00/mo) Payment Link:")
    print(f"  Product ID:       {result['product_id']}")
    print(f"  Price ID:         {result['price_id']}")
    print(f"  Payment Link ID:  {result['payment_link_id']}")
    print(f"  Payment Methods:  {', '.join(result['payment_method_types'])} (Apple Pay enabled automatically)")
    print(f"  Redirect URL:     {result['return_url']}")
    print(f"\nNEW PAYMENT LINK URL:\n  {result['url']}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
