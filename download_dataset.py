import pandas as pd

url = "https://raw.githubusercontent.com/satyajeetkrjha/kaggle-Twitter-US-Airline-Sentiment-/master/Tweets.csv"

print(f"Downloading real dataset from {url}...")
try:
    # Read the CSV directly from the raw GitHub URL
    df = pd.read_csv(url)
    
    # Keep the original sentiment labels — VADER misclassifies many airline complaints
    df_clean = df[['airline', 'text', 'airline_sentiment']].copy()
    df_clean.rename(columns={'airline': 'brand', 'text': 'tweet', 'airline_sentiment': 'pre_sentiment'}, inplace=True)
    df_clean['pre_sentiment'] = df_clean['pre_sentiment'].str.capitalize()  # positive → Positive
    df_clean.dropna(inplace=True)
    
    # Save to a new CSV
    df_clean.to_csv('real_tweets.csv', index=False)
    print(f"Successfully downloaded and saved {len(df_clean)} real tweets to 'real_tweets.csv'!")
    
except Exception as e:
    print(f"Error downloading dataset: {e}")
