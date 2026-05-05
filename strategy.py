from dataclasses import dataclass

import config
from client import KalshiClient, MarketPrice


@dataclass
class Leg:
    ticker: str
    title: str
    yes_ask_cents: int


@dataclass
class Opportunity:
    series_ticker: str
    legs: list[Leg]
    combined_cost: float   # dollars — sum of all YES ask prices
    min_net_receipt: float # dollars — worst-case payout after fees
    profit_pct: float
    count: int             # contracts to buy on each leg


def find_opportunities(client: KalshiClient) -> list[Opportunity]:
    markets = client.get_open_markets()

    # Group by series
    by_series: dict[str, list[MarketPrice]] = {}
    for m in markets:
        if not m.series_ticker:
            continue
        by_series.setdefault(m.series_ticker, []).append(m)

    opportunities = []
    for series_ticker, legs in by_series.items():
        if len(legs) < 2:
            continue
        opp = _evaluate(series_ticker, legs)
        if opp:
            opportunities.append(opp)

    opportunities.sort(key=lambda o: o.profit_pct, reverse=True)
    return opportunities


def _evaluate(series_ticker: str, markets: list[MarketPrice]) -> Opportunity | None:
    valid = [m for m in markets if 1 <= m.yes_ask <= 99]
    if len(valid) < 2:
        return None

    combined_cents = sum(m.yes_ask for m in valid)
    combined_cost = combined_cents / 100.0

    # Worst case: the cheapest YES leg wins → highest profit margin → highest fee taken.
    # We use this as the floor on what we'll receive.
    min_yes_ask_cents = min(m.yes_ask for m in valid)
    min_net_receipt = 1.0 - (1.0 - min_yes_ask_cents / 100.0) * config.FEE_RATE

    if combined_cost >= min_net_receipt:
        return None

    profit_pct = (min_net_receipt - combined_cost) / combined_cost
    if profit_pct < config.MIN_PROFIT_PCT:
        return None

    count = max(1, int(config.TRADE_SIZE_USD / combined_cost))
    legs = [Leg(ticker=m.ticker, title=m.title, yes_ask_cents=m.yes_ask) for m in valid]

    return Opportunity(
        series_ticker=series_ticker,
        legs=legs,
        combined_cost=combined_cost,
        min_net_receipt=min_net_receipt,
        profit_pct=profit_pct,
        count=count,
    )
