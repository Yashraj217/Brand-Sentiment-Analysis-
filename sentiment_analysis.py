import pandas as pd
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
import matplotlib.pyplot as plt
import seaborn as sns
from collections import Counter
import re

def analyze_sentiment(text, analyzer):
    if pd.isna(text):
        return 'Neutral'
    scores = analyzer.polarity_scores(str(text))
    compound = scores['compound']
    
    # Categorize based on compound score
    if compound >= 0.05:
        return 'Positive'
    elif compound <= -0.05:
        return 'Negative'
    else:
        return 'Neutral'

def extract_topics(texts, sentiment_filter=None, sentiments=None):
    # Combine all texts
    if sentiment_filter and sentiments is not None:
        filtered_texts = [t for t, s in zip(texts, sentiments) if s == sentiment_filter]
    else:
        filtered_texts = texts
        
    all_text = ' '.join(filtered_texts).lower()
    
    # Remove simple punctuation and stopwords
    all_text = re.sub(r'[^\w\s]', '', all_text)
    words = all_text.split()
    stopwords = {'the', 'is', 'in', 'and', 'to', 'a', 'my', 'of', 'for', 'it', 'on', 'with', 'so', 'are', 'was', 'very', 'but', 'this', 'have', 'been', 'just', 'new', 'after'}
    words = [w for w in words if w not in stopwords and len(w) > 2]
    
    # Count frequencies
    return Counter(words).most_common(5)

def main():
    print("Loading data...")
    try:
        df = pd.read_csv('real_tweets.csv')
    except FileNotFoundError:
        print("Error: real_tweets.csv not found. Please ensure it's in the same directory.")
        return

    print("Initializing sentiment analyzer...")
    analyzer = SentimentIntensityAnalyzer()
    
    # 1. Analyze Sentiment (Positive vs Negative)
    print("Analyzing sentiment for each tweet...")
    df['Sentiment'] = df['tweet'].apply(lambda x: analyze_sentiment(x, analyzer))
    
    print("\n--- Sentiment Analysis Results (First 5 rows) ---")
    print(df[['brand', 'tweet', 'Sentiment']].head())
    
    # 2. Brand Reputation (Sentiment Ratio per Brand)
    print("\n--- Brand Reputation (Sentiment Counts) ---")
    reputation = df.groupby(['brand', 'Sentiment']).size().unstack(fill_value=0)
    print(reputation)

    # 3. Trending Topics
    print("\n--- Trending Topics ---")
    positive_topics = extract_topics(df['tweet'], 'Positive', df['Sentiment'])
    negative_topics = extract_topics(df['tweet'], 'Negative', df['Sentiment'])
    
    print("Top words in POSITIVE tweets:", positive_topics)
    print("Top words in NEGATIVE tweets:", negative_topics)

    # Visualization
    print("\nGenerating visualizations...")
    sns.set_theme(style="whitegrid")
    
    # Figure 1: Overall Sentiment Distribution
    plt.figure(figsize=(8, 6))
    sentiment_counts = df['Sentiment'].value_counts()
    color_map = {'Positive': '#4CAF50', 'Negative': '#F44336', 'Neutral': '#9E9E9E'}
    colors = [color_map.get(s, '#9E9E9E') for s in sentiment_counts.index]
    plt.pie(sentiment_counts, labels=sentiment_counts.index, autopct='%1.1f%%', startangle=140, colors=colors)
    plt.title('Overall Sentiment Distribution')
    plt.savefig('overall_sentiment.png')
    plt.close()
    
    # Figure 2: Sentiment by Brand
    plt.figure(figsize=(10, 6))
    reputation_reset = df.groupby(['brand', 'Sentiment']).size().reset_index(name='Count')
    sns.barplot(data=reputation_reset, x='brand', y='Count', hue='Sentiment', palette={'Positive': '#4CAF50', 'Negative': '#F44336', 'Neutral': '#9E9E9E'})
    plt.title('Brand Reputation: Sentiment by Brand')
    plt.ylabel('Number of Tweets')
    plt.xlabel('Brand')
    plt.savefig('sentiment_by_brand.png')
    plt.close()
    
    print("Visualizations saved as 'overall_sentiment.png' and 'sentiment_by_brand.png'.")
    print("Done! Check your folder for the output images.")

if __name__ == "__main__":
    main()
