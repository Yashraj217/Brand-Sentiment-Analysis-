from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import pandas as pd
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
from collections import Counter
import re
import os
import asyncio

import random
from datetime import datetime

app = FastAPI()

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.join(BASE_DIR, 'instagram_comments.csv')

# Global variables to cache data
cached_data = None
cached_date = None
_lock = asyncio.Lock()

def sync_daily_data(df):
    today = datetime.now().date().strftime('%Y-%m-%d')
    if 'date' not in df.columns:
        df['date'] = today
        
    latest_date = df['date'].max()
    
    if latest_date < today:
        print(f"Generating new data for {today}...")
        brands = df['brand'].unique()
        new_rows = []
        brand_positive = {
            'Apple':   ["Just copped the new iPhone and I'm obsessed. 📱🔥",
                        "The new MacBook is absolute fire. Best laptop ever.",
                        "Apple never misses. Totally slaying with this update."],
            'Samsung': ["The new Samsung Galaxy is fire, way better than last year. 🔥",
                        "Obsessed with my Samsung foldable. Copped it on sale!",
                        "Samsung copped the W again. Display is so lit."],
        }
        brand_negative = {
            'Apple':   ["Apple is so overpriced it's a joke. Returning my MacBook.",
                        "The new iPhone feels cheap for the price. Apple is overrated.",
                        "Apple support was rude and inconsistent. Pathetic."],
            'Samsung': ["Returning my Samsung phone. Cheap and inconsistent software.",
                        "Samsung arrived damaged and support was rude. Total joke.",
                        "Battery on this Samsung is pathetic. Overrated brand."],
        }
        generic_positive = [
            "Just copped this {brand} piece and I'm obsessed. ✨",
            "The new {brand} collection is absolute fire! 🔥",
            "Finally scored the {brand} drop. Slaying in this fit. 💅",
        ]
        generic_negative = [
            "The {brand} quality feels so cheap. Returning it immediately.",
            "{brand} is overpriced and overrated. Pathetic quality. 😩",
            "My {brand} package arrived damaged and support was rude.",
        ]

        for brand in brands:
            pos = random.choice(brand_positive.get(brand, generic_positive))
            neg = random.choice(brand_negative.get(brand, generic_negative))
            new_rows.append({"brand": brand, "comment": pos if brand in brand_positive else pos.format(brand=brand), "date": today})
            new_rows.append({"brand": brand, "comment": neg if brand in brand_negative else neg.format(brand=brand), "date": today})
            
        new_df = pd.DataFrame(new_rows)
        df = pd.concat([df, new_df], ignore_index=True)
        df.to_csv(CSV_PATH, index=False)
        print(f"Added {len(new_rows)} new comments for {today}.")
    return df

def load_and_analyze():
    global cached_data, cached_date
    today = datetime.now().date().strftime('%Y-%m-%d')
    csv_mtime = os.path.getmtime(CSV_PATH) if os.path.exists(CSV_PATH) else None
    if cached_data is not None and cached_date == today and getattr(load_and_analyze, '_csv_mtime', None) == csv_mtime:
        return cached_data
    load_and_analyze._csv_mtime = csv_mtime

    print(f"Loading data from instagram_comments.csv...")
    try:
        df = pd.read_csv(CSV_PATH)
        df = sync_daily_data(df)
    except FileNotFoundError:
        print("Error: instagram_comments.csv not found.")
        raise FileNotFoundError("instagram_comments.csv not found")

    print(f"Initializing sentiment analyzer for {len(df)} rows...")
    analyzer = SentimentIntensityAnalyzer()
    
    # Custom lexicon for brand context and slang
    custom_lexicon = {
        'fire': 3.0, 'cop': 1.5, 'lit': 2.5, 'slay': 2.0, 'obsessed': 3.5, 
        'chic': 2.0, 'scored': 2.0, 'holy': 2.0,
        'cheap': -2.5, 'returning': -3.0, 'shrunk': -2.5, 'pathetic': -3.5, 
        'overpriced': -2.0, 'overrated': -2.0, 'inconsistent': -2.0, 
        'damaged': -3.0, 'rude': -2.5, 'broke': -1.5, 'ruining': -2.5, 
        'peeling': -2.0, 'joke': -2.0, 'l': -1.5
    }
    analyzer.lexicon.update(custom_lexicon)
    
    def get_sentiment_data(text):
        if pd.isna(text):
            return 0.0, 'Neutral'
        score = analyzer.polarity_scores(str(text))['compound']
        if score >= 0.05: sentiment = 'Positive'
        elif score <= -0.05: sentiment = 'Negative'
        else: sentiment = 'Neutral'
        return score, sentiment

    print("Analyzing sentiment and calculating scores...")
    results = df['comment'].apply(get_sentiment_data)
    df['Score'] = [r[0] for r in results]
    df['Sentiment'] = [r[1] for r in results]

    # Use Kaggle's original labels for real tweets — VADER misclassifies many complaints
    if 'pre_sentiment' in df.columns:
        mask = df['pre_sentiment'].notna()
        df.loc[mask, 'Sentiment'] = df.loc[mask, 'pre_sentiment']
    
    # Brand Reputation
    print("Aggregating brand reputation...")
    reputation = df.groupby(['brand', 'Sentiment']).size().unstack(fill_value=0).to_dict(orient='index')

    # Overall Sentiment
    overall = df['Sentiment'].value_counts().to_dict()

    # Sentiment Over Time
    df['date_only'] = pd.to_datetime(df['date']).dt.strftime('%Y-%m-%d')
    timeline = df.groupby(['date_only', 'Sentiment']).size().unstack(fill_value=0).to_dict(orient='index')

    # Brand Sentiment Score (-1.0 to 1.0)
    def calculate_brand_score(group):
        pos = (group['Sentiment'] == 'Positive').sum()
        neg = (group['Sentiment'] == 'Negative').sum()
        total = len(group)
        return round((pos - neg) / total, 2) if total > 0 else 0
    
    brand_scores = df.groupby('brand').apply(calculate_brand_score).to_dict()

    # Find Most Positive and Most Negative Comment for each brand
    print("Finding extreme comments...")
    extremes = {}
    for brand, group in df.groupby('brand'):
        if group.empty: continue
        max_row = group.loc[group['Score'].idxmax()]
        min_row = group.loc[group['Score'].idxmin()]
        extremes[brand] = {
            "best": {"text": max_row['comment'], "score": round(max_row['Score'], 2)},
            "worst": {"text": min_row['comment'], "score": round(min_row['Score'], 2)}
        }

    # Leaderboard
    leaderboard = sorted(
        [{"brand": b, "score": s} for b, s in brand_scores.items()],
        key=lambda x: x['score'],
        reverse=True
    )

    # Trending Topics
    def extract_topics(sentiment_filter):
        texts = df[df['Sentiment'] == sentiment_filter]['comment'].dropna().astype(str)
        all_text = ' '.join(texts).lower()
        all_text = re.sub(r'[^\w\s]', '', all_text)
        words = all_text.split()
        stopwords = {'the', 'is', 'in', 'and', 'to', 'a', 'my', 'of', 'for', 'it', 'on', 'with', 'so', 'are', 'was', 'very', 'but', 'this', 'have', 'been', 'you', 'tco', 'https', 'http', 'that', 'not', 'your', 'from', 'virginamerica', 'united'}
        words = [w for w in words if w not in stopwords and len(w) > 3]
        return dict(Counter(words).most_common(10))

    print("Extracting trending topics...")
    positive_topics = extract_topics('Positive')
    negative_topics = extract_topics('Negative')

    print("Preparing comment list...")
    comments_list = df[['brand', 'comment', 'Sentiment', 'Score', 'date']].dropna(subset=['brand', 'comment', 'Sentiment', 'date']).to_dict(orient='records')

    cached_data = {
        "overall": overall,
        "reputation": reputation,
        "trending": {
            "positive": positive_topics,
            "negative": negative_topics
        },
        "comments": comments_list,
        "timeline": timeline,
        "brand_scores": brand_scores,
        "extremes": extremes,
        "leaderboard": leaderboard
    }
    cached_date = today
    print("Analysis complete.")
    return cached_data

# Mount static files
STATIC_DIR = os.path.join(BASE_DIR, "static")
if not os.path.exists(STATIC_DIR):
    os.makedirs(STATIC_DIR)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

@app.get("/")
async def read_index():
    return FileResponse(os.path.join(BASE_DIR, "static", "index.html"))

@app.get("/api/data")
async def get_data():
    async with _lock:
        try:
            return await asyncio.to_thread(load_and_analyze)
        except FileNotFoundError as e:
            raise HTTPException(status_code=500, detail=str(e))
