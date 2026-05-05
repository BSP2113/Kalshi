import json
import os
from datetime import datetime, timezone

LEDGER_FILE = os.path.join(os.path.dirname(__file__), "ledger.json")


def _load() -> dict:
    if not os.path.exists(LEDGER_FILE):
        return {"trades": [], "summary": {"total_spent": 0.0, "expected_profit": 0.0, "trade_count": 0}}
    with open(LEDGER_FILE) as f:
        return json.load(f)


def _save(data: dict) -> None:
    with open(LEDGER_FILE, "w") as f:
        json.dump(data, f, indent=2)


def record_trade(opp) -> None:
    data = _load()
    total_cost = opp.combined_cost * opp.count
    expected_profit = (opp.min_net_receipt - opp.combined_cost) * opp.count

    data["trades"].append({
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "series": opp.series_ticker,
        "legs": [{"ticker": l.ticker, "yes_ask_cents": l.yes_ask_cents} for l in opp.legs],
        "count": opp.count,
        "combined_cost": opp.combined_cost,
        "min_net_receipt": opp.min_net_receipt,
        "total_spent": total_cost,
        "expected_profit": expected_profit,
        "profit_pct": opp.profit_pct,
    })

    data["summary"]["total_spent"] += total_cost
    data["summary"]["expected_profit"] += expected_profit
    data["summary"]["trade_count"] += 1

    _save(data)


def print_summary() -> None:
    data = _load()
    s = data["summary"]
    print(f"\n--- Ledger Summary ---")
    print(f"Trades executed : {s['trade_count']}")
    print(f"Total spent     : ${s['total_spent']:.2f}")
    print(f"Expected profit : ${s['expected_profit']:.2f}")
    print(f"----------------------\n")
