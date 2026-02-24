# oura-sdk

A clean Python SDK for the Oura Ring API v2. Returns `pandas` DataFrames so you can slice, plot, and analyze your health data without wrestling with raw JSON.

## Setup

```bash
# Install dependencies
pip install -r requirements.txt

# Set your token
cp .env.example .env
# Edit .env and add your OURA_TOKEN
# Get it from: https://cloud.ouraring.com/personal-access-tokens
```

## Quick Start

```python
import os
from dotenv import load_dotenv
from oura_sdk import OuraClient

load_dotenv()
client = OuraClient()  # reads OURA_TOKEN from env

# Last 30 days of sleep
df = client.get_sleep(days=30)
print(df[["date", "total_sleep_hrs", "deep_sleep_hrs", "efficiency"]])

# Custom date range
df = client.get_sleep("2026-01-01", "2026-02-01")

# Other endpoints
readiness = client.get_readiness(days=90)
activity  = client.get_activity(days=30)
hrv       = client.get_hrv(days=60)
stress    = client.get_stress(days=30)
```

## Available Methods

| Method | Returns |
|--------|---------|
| `get_sleep(start, end, days=30)` | Sleep stages, efficiency, HRV, HR |
| `get_readiness(start, end, days=30)` | Readiness score + all contributors |
| `get_activity(start, end, days=30)` | Steps, calories, activity breakdown |
| `get_hrv(start, end, days=30)` | Daily HRV summary |
| `get_stress(start, end, days=30)` | Stress + recovery minutes |

All duration fields are in **hours** (or minutes where noted). Dates are `datetime64` columns.

## Notebook

Open `analysis.ipynb` for a full 90-day analysis with plots for sleep, HRV, readiness, and bedtime trends.

```bash
jupyter notebook analysis.ipynb
```
