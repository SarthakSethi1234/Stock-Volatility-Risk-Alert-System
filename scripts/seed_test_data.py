"""
seed_test_data.py

Seeds the StockPrices DynamoDB table with fake historical price data so you
can test the volatility/z-score logic end-to-end without waiting for real
history to accumulate.

Usage:
    pip install boto3 --break-system-packages
    python seed_test_data.py

Make sure your AWS credentials are configured (aws configure) and you're
targeting the correct region where your StockPrices table lives.
"""

import boto3
from datetime import datetime, timedelta, timezone

TABLE_NAME = "StockPrices"
TICKER = "AAPL"

# Deliberately volatile price sequence so the z-score logic has something
# meaningful to flag once a real/live price is compared against this history.
PRICES = [150, 151, 149, 152, 148, 153, 147, 155, 145, 160]

dynamodb = boto3.resource("dynamodb")
table = dynamodb.Table(TABLE_NAME)


def seed():
    now = datetime.now(timezone.utc)
    for i, price in enumerate(PRICES):
        # space each fake data point 5 minutes apart, oldest first
        timestamp = (now - timedelta(minutes=(len(PRICES) - i) * 5)).isoformat()
        table.put_item(
            Item={
                "ticker": TICKER,
                "timestamp": timestamp,
                "price": str(price),
            }
        )
        print(f"Seeded {TICKER} @ {timestamp} -> price={price}")

    print(f"\nDone. Seeded {len(PRICES)} price points for {TICKER}.")


if __name__ == "__main__":
    seed()