"""Aave V3 USDC capacity bot — entry point, state machine, and polling loop.

Loads config from ``.env``, constructs the chain client, and polls every
``POLL_INTERVAL_SECONDS``. An ``EdgeDetector`` turns the raw liquidity
series into edge-triggered alerts routed through ``notify``.
"""

import logging
import os
import sys
import time
from decimal import Decimal

from dotenv import load_dotenv

from aave import AaveClient
from notify import alert_capacity_available

logger = logging.getLogger(__name__)


class EdgeDetector:
    """Two-state detector that fires on upward crossings of a threshold.

    State is ``None`` before the first observation, then ``True`` while the
    latest value is at or above the threshold and ``False`` otherwise. A
    firing event occurs when state transitions from ``False``/``None`` to
    ``True``.
    """

    def __init__(self, threshold: Decimal) -> None:
        """Build a detector armed at ``threshold``. Starts in ``None`` state."""
        self.threshold: Decimal = threshold
        self._above: bool | None = None

    def observe(self, value: Decimal) -> bool:
        """Record ``value`` and return ``True`` iff this tick crossed up."""
        now_above: bool = value >= self.threshold
        fired: bool = now_above and not self._above
        self._above = now_above
        return fired


def _require_env(name: str) -> str:
    """Return the env var ``name`` or exit with a clear error."""
    value: str | None = os.getenv(name)
    if not value:
        logger.error("Missing required env var: %s", name)
        sys.exit(1)
    return value


def main() -> None:
    """Entry point: load config, connect, poll forever."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    load_dotenv()

    rpc_url: str = _require_env("RPC_URL")
    threshold: Decimal = Decimal(_require_env("WITHDRAWAL_THRESHOLD_USDC"))
    poll_interval: int = int(_require_env("POLL_INTERVAL_SECONDS"))
    tg_token: str = _require_env("TELEGRAM_BOT_TOKEN")
    tg_chat_id: str = _require_env("TELEGRAM_CHAT_ID")

    logger.info("Connecting to %s", rpc_url)
    client: AaveClient = AaveClient(rpc_url)
    logger.info("aUSDC address resolved: %s", client.atoken_address)
    logger.info(
        "Polling every %ds, alert threshold %s USDC",
        poll_interval,
        f"{threshold:,.0f}",
    )

    detector: EdgeDetector = EdgeDetector(threshold=threshold)

    while True:
        try:
            liquidity: Decimal = client.get_available_liquidity()
            block: int = client.get_block_number()
            fired: bool = detector.observe(liquidity)
            state: str = "ABOVE" if liquidity >= threshold else "BELOW"
            logger.info(
                "block=%d liquidity=%s USDC state=%s",
                block,
                f"{liquidity:,.2f}",
                state,
            )
            if fired:
                logger.info("CAPACITY AVAILABLE \u2014 firing alerts")
                alert_capacity_available(
                    liquidity_usdc=liquidity,
                    threshold_usdc=threshold,
                    block_number=block,
                    tg_token=tg_token,
                    tg_chat_id=tg_chat_id,
                )
        except Exception as exc:  # noqa: BLE001 — keep the loop alive on any error
            logger.warning("tick failed: %s", exc)

        time.sleep(poll_interval)


if __name__ == "__main__":
    main()
