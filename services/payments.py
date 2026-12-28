"""Configurable VIP payment provider integrations (Chapa, Stripe, Telebirr, Manual)."""

from __future__ import annotations

import json
import logging
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import Optional

from config import settings

logger = logging.getLogger("zodmate.payments")


@dataclass
class CheckoutSessionResult:
    provider: str
    reference: str
    checkout_url: Optional[str]
    instructions: str


def available_providers() -> list[str]:
    providers = []
    if settings.chapa_secret_key:
        providers.append("chapa")
    if settings.stripe_secret_key:
        providers.append("stripe")
    if settings.telebirr_app_id and settings.telebirr_merchant_id:
        providers.append("telebirr")
    providers.append("manual")
    return providers


def create_checkout_session(
    provider: str,
    user_id: int,
    plan_code: str,
    plan_name: str,
    amount_etb: float,
    amount_usd: float,
) -> CheckoutSessionResult:
    ref = f"ZOD-{user_id}-{plan_code}-{int(__import__('time').time())}"

    if provider == "chapa" and settings.chapa_secret_key:
        payload = json.dumps(
            {
                "amount": str(amount_etb),
                "currency": "ETB",
                "tx_ref": ref,
                "callback_url": settings.payment_callback_url or "https://example.com/chapa/callback",
                "customization": {"title": f"Zodmate {plan_name}", "description": "VIP Membership"},
            }
        ).encode("utf-8")
        req = urllib.request.Request(
            "https://api.chapa.co/v1/transaction/initialize",
            data=payload,
            headers={
                "Authorization": f"Bearer {settings.chapa_secret_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                body = json.loads(resp.read().decode("utf-8"))
                checkout_url = (body.get("data") or {}).get("checkout_url")
                return CheckoutSessionResult(
                    provider="chapa",
                    reference=ref,
                    checkout_url=checkout_url,
                    instructions="Complete payment on Chapa's hosted checkout page, then submit confirmation.",
                )
        except Exception as exc:
            logger.warning("Chapa initialization failed (%s); falling back to manual instructions.", exc)

    if provider == "stripe" and settings.stripe_secret_key:
        form = urllib.parse.urlencode(
            {
                "mode": "payment",
                "success_url": settings.payment_callback_url or "https://t.me/",
                "cancel_url": settings.payment_callback_url or "https://t.me/",
                "line_items[0][price_data][currency]": "usd",
                "line_items[0][price_data][product_data][name]": f"Zodmate {plan_name}",
                "line_items[0][price_data][unit_amount]": str(int(round(amount_usd * 100))),
                "line_items[0][quantity]": "1",
                "client_reference_id": ref,
            }
        ).encode("utf-8")
        req = urllib.request.Request(
            "https://api.stripe.com/v1/checkout/sessions",
            data=form,
            headers={
                "Authorization": f"Bearer {settings.stripe_secret_key}",
                "Content-Type": "application/x-www-form-urlencoded",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                body = json.loads(resp.read().decode("utf-8"))
                return CheckoutSessionResult(
                    provider="stripe",
                    reference=str(body.get("id") or ref),
                    checkout_url=body.get("url"),
                    instructions="Complete payment via Stripe Hosted Checkout. Zodmate never collects raw card details.",
                )
        except Exception as exc:
            logger.warning("Stripe checkout creation failed (%s).", exc)

    if provider == "telebirr":
        return CheckoutSessionResult(
            provider="telebirr",
            reference=ref,
            checkout_url=None,
            instructions=(
                f"Pay {amount_etb:.2f} ETB via Telebirr (Merchant ID: {settings.telebirr_merchant_id or 'Configured by Admin'}) "
                f"using reference <code>{ref}</code>, then send your receipt screenshot or transaction ID here."
            ),
        )

    return CheckoutSessionResult(
        provider="manual",
        reference=ref,
        checkout_url=None,
        instructions=(
            f"Send your payment receipt screenshot or transaction reference for <b>{plan_name}</b> "
            f"({amount_etb:.0f} ETB / ${amount_usd:.2f} USD). Reference: <code>{ref}</code>. "
            "A Payment Administrator will review and activate your VIP membership."
        ),
    )
