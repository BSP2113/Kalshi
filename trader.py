import logging

import config
import ledger
from client import KalshiClient
from strategy import Opportunity

log = logging.getLogger(__name__)


def execute(client: KalshiClient, opp: Opportunity) -> bool:
    label = "[DRY RUN] " if config.DRY_RUN else ""
    log.info(
        f"{label}Opportunity: series={opp.series_ticker}  legs={len(opp.legs)}  "
        f"cost=${opp.combined_cost:.2f}  min_payout=${opp.min_net_receipt:.2f}  "
        f"profit={opp.profit_pct:.2%}  count={opp.count}"
    )
    for leg in opp.legs:
        log.info(f"  {leg.ticker}: YES ask={leg.yes_ask_cents}¢  {leg.title}")

    if config.DRY_RUN:
        ledger.record_trade(opp)
        log.info("[DRY RUN] Trade recorded (no orders placed)")
        return True

    try:
        for leg in opp.legs:
            result = client.place_order(
                ticker=leg.ticker,
                price_cents=leg.yes_ask_cents,
                count=opp.count,
            )
            log.info(f"Order placed: {leg.ticker}  result={result}")
        ledger.record_trade(opp)
        return True
    except Exception as e:
        log.error(f"Order failed: {e}")
        return False
