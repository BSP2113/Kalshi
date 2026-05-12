import logging

import config
import ledger
from client import KalshiClient
from strategy import Opportunity

log = logging.getLogger(__name__)


def execute(client: KalshiClient, opp: Opportunity) -> bool:
    label = "[DRY RUN] " if config.DRY_RUN else ""
    direction_label = "BUY NO" if opp.direction == "no" else "BUY YES"
    log.info(
        f"{label}Opportunity ({direction_label}): series={opp.series_ticker}  legs={len(opp.legs)}  "
        f"cost=${opp.combined_cost:.2f}  min_payout=${opp.min_net_receipt:.2f}  "
        f"profit={opp.profit_pct:.2%}  count={opp.count}"
    )
    for leg in opp.legs:
        if opp.direction == "yes":
            log.info(f"  {leg.ticker}: YES ask={leg.yes_ask_cents}¢  {leg.title}")
        else:
            log.info(f"  {leg.ticker}: NO ask={100 - leg.yes_bid_cents}¢  {leg.title}")

    if config.DRY_RUN:
        ledger.record_trade(opp)
        log.info("[DRY RUN] Trade recorded (no orders placed)")
        return True

    try:
        for leg in opp.legs:
            if opp.direction == "yes":
                price_cents, side = leg.yes_ask_cents, "yes"
            else:
                price_cents, side = 100 - leg.yes_bid_cents, "no"
            result = client.place_order(
                ticker=leg.ticker,
                price_cents=price_cents,
                count=opp.count,
                side=side,
            )
            log.info(f"Order placed: {leg.ticker}  side={side}  result={result}")
        ledger.record_trade(opp)
        return True
    except Exception as e:
        log.error(f"Order failed: {e}")
        return False
