"""Alert dispatch: Telegram only.

Best-effort delivery; failures log a warning and return so the polling
loop stays alive.
"""

import logging
from decimal import Decimal

import requests

logger = logging.getLogger(__name__)

_TELEGRAM_API: str = "https://api.telegram.org/bot{token}/sendMessage"
_REQUEST_TIMEOUT_SECONDS: int = 10


def send_telegram(token: str, chat_id: str, message: str) -> None:
    """POST ``message`` to the Telegram Bot API. Logs and swallows errors."""
    try:
        response = requests.post(
            _TELEGRAM_API.format(token=token),
            json={"chat_id": chat_id, "text": message, "parse_mode": "HTML"},
            timeout=_REQUEST_TIMEOUT_SECONDS,
        )
        response.raise_for_status()
    except requests.RequestException as exc:
        logger.warning("Telegram notify failed: %s", exc)


def alert_capacity_available(
    liquidity_usdc: Decimal,
    threshold_usdc: Decimal,
    block_number: int,
    tg_token: str,
    tg_chat_id: str,
) -> None:
    """Send a capacity-available alert to Telegram."""
    title: str = "Aave V3 USDC \u2014 Capacity available"
    body: str = (
        f"Available liquidity: {liquidity_usdc:,.2f} USDC "
        f"(threshold {threshold_usdc:,.0f})\n"
        f"Block: {block_number:,}"
    )
    send_telegram(tg_token, tg_chat_id, f"<b>{title}</b>\n{body}")
