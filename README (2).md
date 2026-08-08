# Stock Volatility & Risk Alert System

A serverless AWS pipeline that monitors live stock prices, detects statistically
abnormal movements using rolling volatility and z-score analysis, and sends
real-time alerts — fully automated, zero servers to manage.

![AWS](https://img.shields.io/badge/AWS-Serverless-orange)
![Python](https://img.shields.io/badge/Python-3.12-blue)
![License](https://img.shields.io/badge/License-MIT-green)

---

## Overview

Manually watching a stock's price for unusual movement doesn't scale. This
project automates that: a scheduled Lambda function fetches live prices for a
watchlist of tickers, compares each move against that stock's own recent
volatility, and only alerts when the movement is statistically significant —
reducing noise while still catching genuine anomalies early.

**At a glance:**
- Polls **5 tickers** every **30 minutes** during market hours
- Flags moves with a **z-score > 2.0** or rolling volatility **> 3%**
- **100% serverless** — pay-per-use, no infrastructure to manage
- Average Lambda execution time: **~1.6 seconds** per cycle

---

## Architecture

```mermaid
flowchart LR
    A[EventBridge<br/>Scheduled Trigger<br/>every 30 min] --> B[Lambda<br/>StockVolatilityAlert]
    B --> C[(DynamoDB<br/>StockPrices)]
    B --> D[Market Data API<br/>Twelve Data]
    B --> E[SNS Topic<br/>StockRiskAlerts]
    E --> F[Email Alert]
    B --> G[CloudWatch Logs]

    style A fill:#f9a825,color:#000
    style B fill:#ff9900,color:#000
    style C fill:#4053d6,color:#fff
    style E fill:#e35b5b,color:#fff
    style G fill:#759ce8,color:#000
```

---

## How It Works

1. **Fetch** — pulls the live price for each watched ticker from the market data API
2. **Retrieve history** — queries the last 20 stored prices for that ticker from DynamoDB
3. **Compute returns** — converts prices into percentage changes, since raw price deltas aren't comparable across stocks of different magnitudes
4. **Baseline** — calculates the mean and standard deviation of recent returns (the stock's rolling volatility)
5. **Score** — computes a z-score for the latest move: how many standard deviations from "normal" is today's move?
6. **Flag** — if `|z-score| > 2.0` or rolling volatility `> 3%`, the ticker is marked risky
7. **Alert** — if any ticker is flagged, a consolidated email is sent via SNS
8. **Persist** — every fetched price is saved back to DynamoDB, improving the historical baseline over time

---

## Tech Stack

| Layer | Service |
|---|---|
| Compute | AWS Lambda (Python 3.12) |
| Scheduling | Amazon EventBridge |
| Storage | Amazon DynamoDB |
| Notifications | Amazon SNS |
| Monitoring | Amazon CloudWatch Logs |
| Market Data | Twelve Data API |

---

## Folder Structure

```
stock-volatility-alert/
├── README.md
├── architecture.png              # optional exported diagram
├── lambda/
│   └── app.py                    # main monitoring Lambda
├── infra/
│   ├── trust-policy.json         # Lambda execution role trust policy
│   └── permissions-policy.json   # DynamoDB / SNS / Logs permissions
├── scripts/
│   └── seed_test_data.py         # seeds DynamoDB with test price history
```

---

## Setup

Summary:

1. Create the `StockPrices` DynamoDB table
2. Create an SNS topic and subscribe your email
3. Create an IAM role for Lambda with scoped DynamoDB/SNS/Logs permissions
4. Deploy the Lambda function with your market-data API key as an environment variable
5. Create an EventBridge schedule rule to trigger it every 30 minutes

### Environment Variables

| Variable | Description |
|---|---|
| `DYNAMO_TABLE` | Name of the DynamoDB table (`StockPrices`) |
| `SNS_TOPIC_ARN` | ARN of the SNS topic for alerts |
| `TWELVEDATA_API_KEY` | API key for the market data provider |

---

## Sample Output

```json
{
  "ticker": "AAPL",
  "price": 313.30,
  "latest_return_pct": 108.87,
  "rolling_volatility_pct": 34.31,
  "z_score": 2.82,
  "is_risky": true
}
```

---

