import base64
import time
import uuid
from dataclasses import dataclass
from urllib.parse import urlparse

import requests
from requests.auth import AuthBase

import config


@dataclass
class MarketPrice:
    ticker: str
    series_ticker: str
    title: str
    yes_ask: int  # cents, 1-99; 0 means no ask available
    yes_bid: int  # cents, 1-99; 0 means no bid available


class _ApiKeyAuth(AuthBase):
    def __init__(self, key_id: str, private_key):
        self.key_id = key_id
        self.private_key = private_key

    def __call__(self, r: requests.PreparedRequest) -> requests.PreparedRequest:
        from cryptography.hazmat.primitives import hashes
        from cryptography.hazmat.primitives.asymmetric import padding

        ts = str(int(time.time() * 1000))
        path = urlparse(r.url).path
        msg = (ts + r.method.upper() + path).encode()
        sig = self.private_key.sign(
            msg,
            padding.PSS(mgf=padding.MGF1(hashes.SHA256()), salt_length=padding.PSS.DIGEST_LENGTH),
            hashes.SHA256(),
        )
        sig_b64 = base64.b64encode(sig).decode()

        r.headers["KALSHI-ACCESS-KEY"] = self.key_id
        r.headers["KALSHI-ACCESS-SIGNATURE"] = sig_b64
        r.headers["KALSHI-ACCESS-TIMESTAMP"] = ts
        return r


class KalshiClient:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})

        if config.KALSHI_API_KEY_ID and config.KALSHI_PRIVATE_KEY_PATH:
            from cryptography.hazmat.primitives import serialization
            with open(config.KALSHI_PRIVATE_KEY_PATH, "rb") as f:
                key = serialization.load_pem_private_key(f.read(), password=None)
            self.session.auth = _ApiKeyAuth(config.KALSHI_API_KEY_ID, key)
        else:
            self._login()

    def _login(self):
        resp = self.session.post(f"{config.BASE_URL}/login", json={
            "email": config.EMAIL,
            "password": config.PASSWORD,
        })
        resp.raise_for_status()
        token = resp.json()["token"]
        self.session.headers["Authorization"] = f"Bearer {token}"

    def get_open_markets(self) -> list[MarketPrice]:
        markets = []
        cursor = None
        while True:
            params: dict = {"status": "open", "limit": 200}
            if cursor:
                params["cursor"] = cursor
            resp = self.session.get(f"{config.BASE_URL}/markets", params=params)
            resp.raise_for_status()
            data = resp.json()

            for m in data.get("markets", []):
                yes_ask = int(m.get("yes_ask") or 0)
                yes_bid = int(m.get("yes_bid") or 0)
                if yes_ask <= 0 and yes_bid <= 0:
                    continue
                markets.append(MarketPrice(
                    ticker=m["ticker"],
                    series_ticker=m.get("series_ticker", ""),
                    title=m.get("title", m["ticker"]),
                    yes_ask=yes_ask,
                    yes_bid=yes_bid,
                ))

            cursor = data.get("cursor")
            if not cursor:
                break

        return markets

    def place_order(self, ticker: str, price_cents: int, count: int, side: str = "yes") -> dict:
        price_key = "yes_price" if side == "yes" else "no_price"
        resp = self.session.post(f"{config.BASE_URL}/portfolio/orders", json={
            "ticker": ticker,
            "client_order_id": str(uuid.uuid4()),
            "action": "buy",
            "side": side,
            "type": "limit",
            price_key: price_cents,
            "count": count,
            "time_in_force": "fill_or_kill",
        })
        resp.raise_for_status()
        return resp.json()

    def get_balance(self) -> float:
        resp = self.session.get(f"{config.BASE_URL}/portfolio/balance")
        if not resp.ok:
            raise RuntimeError(f"balance {resp.status_code}: {resp.text}")
        return resp.json().get("balance", 0) / 100  # cents → dollars
