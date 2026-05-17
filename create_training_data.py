import pandas as pd
import numpy as np
from modules.news_loader import _load_cache
from modules.data_loader import load
from pathlib import Path

# Load EDGAR filings
edgar_cache = Path("data/news/edgar/AAPL.parquet")
if edgar_cache.exists():
    filings = pd.read_parquet(edgar_cache)
    print(f"Loaded {len(filings)} AAPL filings")

    # Load price data
    aapl = load("AAPL")

    # Create labels: forward return over 30 days
    filings['filing_date'] = pd.to_datetime(filings['published_at'])
    filings = filings.sort_values('filing_date')

    labels = []
    for idx, row in filings.iterrows():
        filing_date = row['filing_date']

        # Get price at filing date
        prices_after = aapl[aapl.index >= filing_date]
        if len(prices_after) < 30:
            labels.append(None)
            continue

        price_now = prices_after.iloc[0]['Close']
        price_30d = prices_after.iloc[min(30, len(prices_after)-1)]['Close']

        forward_return = (price_30d - price_now) / price_now

        # Label: 1 if > 5%, 0 if -5% to 5%, -1 if < -5%
        if forward_return > 0.05:
            label = 1
        elif forward_return < -0.05:
            label = -1
        else:
            label = 0
        labels.append(label)

    filings['label'] = labels

    # Save for Colab
    training_df = filings[['filing_text', 'label']].dropna()
    training_df.to_csv('filings_training_data.csv', index=False)

    print(f"\nTraining data saved: {len(training_df)} labeled filings")
    print(f"Label distribution:\n{training_df['label'].value_counts().to_dict()}")
    print("\nFirst row sample:")
    print(training_df.iloc[0]['filing_text'][:500])
else:
    print("EDGAR cache not found. Run fetch_edgar('AAPL') first.")
