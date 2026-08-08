import os
import json
import boto3
import urllib.request
import statistics
from datetime import datetime, timezone
from boto3.dynamodb.conditions import Key

TICKERS = ["AAPL", "TSLA", "NVDA", "MSFT", "AMZN"] # change as per your stocks
LOOKBACK = 20          # how many past price points to keep per ticker
MIN_HISTORY = 10        # minimum points needed before computing volatility
Z_THRESHOLD = 2.0       # flag if latest return z-score exceeds this
VOL_THRESHOLD = 0.03    # flag if rolling std dev of returns exceeds 3%

TABLE_NAME = os.environ["DYNAMO_TABLE"]
SNS_TOPIC_ARN = os.environ["SNS_TOPIC_ARN"]
API_KEY = os.environ["TWELVEDATA_API_KEY"]

dynamodb = boto3.resource("dynamodb")
table = dynamodb.Table(TABLE_NAME)
sns = boto3.client("sns")


def fetch_price(ticker):
    url = f"https://api.twelvedata.com/price?symbol={ticker}&apikey={API_KEY}"
    with urllib.request.urlopen(url, timeout=10) as resp:
        data = json.loads(resp.read().decode())
    return float(data["price"])


def get_price_history(ticker, limit=LOOKBACK):
    resp = table.query(
        KeyConditionExpression=Key("ticker").eq(ticker),
        ScanIndexForward=False,   # newest first
        Limit=limit,
    )
    items = resp.get("Items", [])
    items.sort(key=lambda x: x["timestamp"])  # oldest -> newest
    return [float(i["price"]) for i in items]


def save_price(ticker, price, timestamp):
    table.put_item(Item={
        "ticker": ticker,
        "timestamp": timestamp,
        "price": str(price),
    })


def compute_returns(prices):
    return [(prices[i] - prices[i - 1]) / prices[i - 1]
            for i in range(1, len(prices))]


def analyze_ticker(ticker, current_price):
    history = get_price_history(ticker)
    history.append(current_price)

    if len(history) < MIN_HISTORY:
        return None  # not enough data yet

    returns = compute_returns(history)
    if len(returns) < 2:
        return None

    mean_r = statistics.mean(returns)
    std_r = statistics.pstdev(returns)
    latest_return = returns[-1]

    z_score = (latest_return - mean_r) / std_r if std_r > 0 else 0

    is_risky = abs(z_score) > Z_THRESHOLD or std_r > VOL_THRESHOLD

    return {
        "ticker": ticker,
        "price": current_price,
        "latest_return_pct": round(latest_return * 100, 2),
        "rolling_volatility_pct": round(std_r * 100, 2),
        "z_score": round(z_score, 2),
        "is_risky": is_risky,
    }


def send_alert(flagged):
    lines = ["⚠️ Stock Risk Alert — abnormal moves detected:\n"]
    for f in flagged:
        lines.append(
            f"- {f['ticker']}: price ${f['price']:.2f}, "
            f"move {f['latest_return_pct']}%, "
            f"volatility {f['rolling_volatility_pct']}%, "
            f"z-score {f['z_score']}"
        )
    message = "\n".join(lines)

    sns.publish(
        TopicArn=SNS_TOPIC_ARN,
        Subject="Stock Volatility Alert",
        Message=message,
    )


def handler(event, context):
    timestamp = datetime.now(timezone.utc).isoformat()
    results = []
    flagged = []

    for ticker in TICKERS:
        try:
            price = fetch_price(ticker)
            analysis = analyze_ticker(ticker, price)
            save_price(ticker, price, timestamp)

            if analysis:
                results.append(analysis)
                if analysis["is_risky"]:
                    flagged.append(analysis)
        except Exception as e:
            print(f"Error processing {ticker}: {e}")

    print(json.dumps(results, indent=2))

    if flagged:
        send_alert(flagged)
        print(f"Alert sent for {len(flagged)} ticker(s).")
    else:
        print("No risk events this cycle.")

    return {"statusCode": 200, "body": json.dumps(results)}