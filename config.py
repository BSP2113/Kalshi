import os
from dotenv import load_dotenv

load_dotenv()

# Kalshi API
BASE_URL = os.getenv("KALSHI_BASE_URL", "https://api.elections.kalshi.com/trade-api/v2")
# Auth option 1: email + password
EMAIL = os.getenv("KALSHI_EMAIL", "")
PASSWORD = os.getenv("KALSHI_PASSWORD", "")
# Auth option 2: API key (preferred for bots — set both to use)
KALSHI_API_KEY_ID = os.getenv("KALSHI_API_KEY_ID", "")
KALSHI_PRIVATE_KEY_PATH = os.getenv("KALSHI_PRIVATE_KEY_PATH", "")

# Strategy
DRY_RUN = os.getenv("DRY_RUN", "true").lower() == "true"
TRADE_SIZE_USD = float(os.getenv("TRADE_SIZE_USD", "10.0"))

# Kalshi charges ~7% of profit as fees on most markets.
# Check your actual rate at kalshi.com/account/fee-schedule.
FEE_RATE = float(os.getenv("FEE_RATE", "0.07"))

# Extra buffer above break-even before pulling the trigger
MIN_PROFIT_PCT = float(os.getenv("MIN_PROFIT_PCT", "0.005"))

# Seconds between full market scans
POLL_INTERVAL = int(os.getenv("POLL_INTERVAL", "60"))
