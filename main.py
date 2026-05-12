import logging
import time

import config
import ledger
from client import KalshiClient
from strategy import find_opportunities
from trader import execute

logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
log = logging.getLogger(__name__)


def main():
    mode = "DRY RUN" if config.DRY_RUN else "LIVE"
    log.info(f"Starting Kalshi arb bot  |  mode={mode}  size=${config.TRADE_SIZE_USD}  "
             f"min_profit={config.MIN_PROFIT_PCT:.1%}  poll={config.POLL_INTERVAL}s")

    client = KalshiClient()
    log.info(f"Logged in  |  balance=${client.get_balance():.2f}")

    scan = 0
    while True:
        scan += 1
        log.info(f"Scan #{scan} — fetching markets...")

        try:
            opportunities = find_opportunities(client)
        except Exception as e:
            log.error(f"Scan failed: {e}")
            time.sleep(config.POLL_INTERVAL)
            continue

        if not opportunities:
            log.info("No opportunities found this scan.")
        else:
            log.info(f"Found {len(opportunities)} opportunity/ies:")
            for opp in opportunities:
                execute(client, opp)

        ledger.print_summary()
        log.info(f"Sleeping {config.POLL_INTERVAL}s...")
        time.sleep(config.POLL_INTERVAL)


if __name__ == "__main__":
    main()
