# Brand Sentiment Analysis Dashboard

A real-time social media sentiment analysis dashboard built with FastAPI and Chart.js. Analyzes 30,000+ comments across 18 brands to surface reputation scores, trending topics, and customer feedback insights.

![Dashboard Preview](static/styles.css)

---

## Features

- **Sentiment Score** — Net sentiment score (-1.0 to +1.0) per brand using VADER NLP with a custom slang/brand lexicon
- **Brand Leaderboard** — Live-ranked brands by sentiment score, clickable to filter the full dashboard
- **Brand Reputation Chart** — Side-by-side Positive / Negative / Neutral breakdown per brand
- **Sentiment Trend Over Time** — Line chart showing daily sentiment movement, filterable by brand
- **Trending Topics** — Top 10 words driving positive and negative sentiment
- **Wall of Fame / Wall of Shame** — Highest and lowest scored comments per brand using real VADER scores
- **Comment Feed** — Searchable, filterable full comment list with brand/date filters
- **Export** — Download full analysis as JSON

---

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | Python, FastAPI, Uvicorn |
| NLP | VADER Sentiment (`vaderSentiment`) |
| Data | Pandas |
| Frontend | Vanilla JS, Chart.js |
| Styling | CSS (glassmorphism dark theme) |

---

## Project Structure

```
├── app.py                    # FastAPI server — data loading, sentiment analysis, API endpoints
├── generate_large_dataset.py # Generates 30,000 comments (real tweets + mock brand data)
├── download_dataset.py       # Downloads real US airline tweets from Kaggle via GitHub
├── sentiment_analysis.py     # Standalone script — VADER analysis + matplotlib charts
├── requirements.txt          # Python dependencies
├── instagram_comments.csv    # Main dataset (generated)
├── real_tweets.csv           # Real airline tweets (downloaded)
└── static/
    ├── index.html            # Dashboard UI
    ├── app.js                # Frontend logic — charts, filters, rendering
    └── styles.css            # Dark glassmorphism theme
```

---

## Setup

**1. Install dependencies**

```bash
pip install -r requirements.txt
```

**2. (Optional) Download real tweet data**

```bash
python download_dataset.py
```

This fetches ~14,000 real US airline tweets from a public Kaggle dataset. Skip this step if `real_tweets.csv` already exists.

**3. Generate the dataset**

```bash
python generate_large_dataset.py
```

Produces `instagram_comments.csv` with 30,000 comments across 18 brands. Blends real tweets with templated mock data at realistic positive/negative ratios per brand.

**4. Start the server**

```bash
uvicorn app:app --reload
```

**5. Open the dashboard**

```
http://localhost:8000
```

---

## Brands Covered

18 brands across tech, fashion, food, and airlines:

`Apple` `Samsung` `Amazon` `Nike` `Adidas` `Lululemon` `Glossier` `Sephora` `Starbucks` `McDonalds` `Zara` `H&M` `Virgin America` `United` `US Airways` `Delta` `Southwest` `American`

---

## How It Works

1. On first request, `app.py` loads `instagram_comments.csv` and runs VADER sentiment analysis on every comment
2. A custom lexicon boosts slang accuracy (`fire`, `lit`, `obsessed`, `pathetic`, `overpriced`, etc.)
3. Real tweets use their original Kaggle labels instead of VADER predictions (VADER misclassifies many airline complaints)
4. Results are cached in memory for the rest of the day — subsequent requests are instant
5. Each day, two new synthetic comments per brand are auto-appended to simulate a live data feed

---

## Dataset Generation

`generate_large_dataset.py` builds the dataset in two layers:

- **Real data** — Up to 500 tweets per airline brand from the Kaggle US Airline Sentiment dataset
- **Mock data** — Templated comments cycled and shuffled to reach 30,000 total, with brand-specific positive/negative ratios (e.g. Glossier 62% positive, McDonalds 28% positive)

To change the target size, edit `TARGET` in `generate_large_dataset.py`:

```python
TARGET = 30_000
```

---

## Standalone Analysis Script

`sentiment_analysis.py` runs VADER analysis independently and saves two matplotlib charts:

```bash
python sentiment_analysis.py
```

Outputs:
- `overall_sentiment.png` — Pie chart of overall sentiment distribution
- `sentiment_by_brand.png` — Grouped bar chart of sentiment by brand
