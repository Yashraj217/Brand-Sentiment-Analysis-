import pandas as pd
import random
from datetime import datetime, timedelta
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

TARGET = 30_000
# Cap real tweets per brand by total count (not per sentiment) — preserves natural sentiment distribution
REAL_CAP_PER_BRAND = 500

# Realistic sentiment profiles per mock brand so leaderboard has meaningful spread
# (positive_ratio, negative_ratio) — neutral fills the rest
BRAND_RATIOS = {
    'Glossier':   (0.62, 0.18),
    'Lululemon':  (0.57, 0.23),
    'Sephora':    (0.55, 0.25),
    'Nike':       (0.48, 0.32),
    'Adidas':     (0.45, 0.35),
    'Starbucks':  (0.44, 0.36),
    'Apple':      (0.40, 0.40),
    'Samsung':    (0.37, 0.43),
    'Amazon':     (0.36, 0.44),
    'Zara':       (0.33, 0.47),
    'H&M':        (0.30, 0.50),
    'McDonalds':  (0.28, 0.52),
}

brand_templates = {
    'Apple': {
        'positive': [
            "Just copped the new iPhone and I'm obsessed. 📱🔥",
            "The new MacBook is absolute fire. Best laptop I've ever owned.",
            "Apple's design is so chic, nothing else compares.",
            "Scored the new AirPods Pro and the noise cancellation is lit. 🎧",
            "Apple never misses. The new iOS update is slaying.",
            "The Apple Watch Ultra is fire. Totally worth every penny.",
            "Obsessed with my new iPad Pro. Apple copped another W. ✨",
            "Apple support sorted my issue in minutes. Holy good service.",
            "The M3 MacBook performance is insane. Apple is slaying.",
            "Just copped the iPhone Pro Max. The camera is absolutely fire.",
            "AirPods battery life improved so much. Obsessed with the quality.",
            "The Apple Store experience is so chic. Scored a great deal.",
            "Finally copped the Apple Vision Pro. Mind blown. Totally lit. 🤩",
            "Apple's ecosystem is unmatched. Obsessed with how everything syncs.",
            "The new iPhone color is so chic. Copped the limited edition. 💅",
            "Apple Watch is slaying every fitness goal I set.",
            "The MacBook Air is so light and fire. Scored it on sale!",
            "Apple's Face ID is so lit. Unlocks instantly every time.",
            "Copped AirPods Max and the sound quality is holy good.",
            "Apple keyboard feel is so chic. Obsessed with typing on it.",
        ],
        'negative': [
            "Apple is so overpriced it's a joke. Returning my MacBook.",
            "The new iPhone feels cheap for the price. Apple is overrated.",
            "Apple has damaged my loyalty with these prices. Pathetic.",
            "My AirPod coating is already peeling after two months.",
            "Apple support was rude and inconsistent. Never again. 😡",
            "Broke my iPhone screen and Apple quoted a ridiculous repair price. Joke.",
            "Apple is overrated. Fine camera but way overpriced.",
            "Battery life on this Apple device is pathetic. Returning it.",
            "Apple removed the charging brick. Overpriced and a cheap move.",
            "My MacBook broke after 1 year. Apple refused to fix it. Pathetic.",
            "Apple repair costs are a joke. Overpriced for a cracked screen.",
            "The iPhone update is ruining battery life. Inconsistent quality.",
            "Apple customer service was rude. Damaged my trust completely.",
            "Paid premium for a product that peeled after weeks. Cheap.",
            "Apple is overrated and overpriced. So many better options.",
            "Returning the MacBook. Build quality feels cheap for the cost.",
            "Apple support is pathetic. Inconsistent answers every call.",
            "My AirPods broke in 3 months. Quality has really gone down.",
            "Apple is ruining their brand with overpriced accessories.",
            "The iPhone overheats constantly. Inconsistent and frustrating.",
        ],
        'neutral': [
            "Anyone tried the new Apple Vision Pro? Thoughts?",
            "Comparing Apple to Samsung for my next phone. Undecided.",
            "Is the new MacBook worth upgrading from the M1?",
            "Just saw the new Apple ad. Not sure what to think.",
            "Trying out the new Apple software update today.",
            "Does Apple still offer student discounts on laptops?",
            "Is the latest iPhone actually better than the previous gen?",
            "How does Apple's trade-in program compare to Samsung's?",
            "Anyone know if the new Apple Watch has better battery this year?",
            "Thinking of switching from Android to Apple. Worth it?",
            "Is AppleCare+ worth getting for the new iPhone?",
            "Does Apple ship internationally?",
            "Which Apple laptop is better for video editing?",
            "Has anyone compared the new iPhone camera to the Pixel?",
            "Is the iPad Pro or MacBook Air better for students?",
            "When does the next Apple product line drop?",
            "Just watched the Apple event. Some interesting products shown.",
            "Thinking about Apple Watch for fitness tracking. Any thoughts?",
            "How long does Apple support older iPhone models?",
            "Is it worth waiting for the next iPhone generation?",
        ]
    },
    'Samsung': {
        'positive': [
            "The new Samsung Galaxy is fire, way better than last year. 🔥",
            "Obsessed with my Samsung foldable. Copped it on sale! 💅",
            "Scored a Samsung TV deal and the picture quality is lit.",
            "Samsung's new camera is slaying the competition honestly.",
            "Just copped the Samsung Galaxy S series. Display is so chic.",
            "Samsung copped the W here. Best Android phone hands down.",
            "The new Samsung Buds are fire. Obsessed with the bass.",
            "Samsung OLED display is holy good. Scored one for half price.",
            "Samsung's foldable is so chic and innovative. Obsessed.",
            "Copped the Samsung Galaxy Ultra. Camera is absolutely fire.",
            "Samsung fast charging is lit. Full charge in under an hour.",
            "The Samsung gaming monitor is fire. Slaying every session.",
            "Samsung delivered fast and the packaging is so chic.",
            "Scored the Samsung Frame TV. Looks so chic on the wall.",
            "Samsung's software update is lit. So many new features.",
            "Obsessed with Samsung display brightness. So clear outdoors. 🔥",
            "Copped a Samsung tablet for work. Performance is holy good.",
            "Samsung trade-in deal is fire. Got great value for my old phone.",
            "The Samsung smartwatch is slaying my fitness goals every week.",
            "Samsung earbuds noise cancellation is lit. Obsessed with quality.",
        ],
        'negative': [
            "Samsung is overrated. My screen cracked way too easily. 😩",
            "Returning my Samsung phone. Software feels cheap and inconsistent.",
            "Samsung customer support was rude and completely unhelpful.",
            "My Samsung device arrived damaged and they ignored me. Joke.",
            "Battery on this Samsung broke after 3 months. Pathetic quality.",
            "Samsung is overpriced for mid-range specs. Ruining their brand.",
            "The Samsung app is always crashing. Inconsistent and frustrating.",
            "My Samsung coating is already peeling. Cheap build quality.",
            "Samsung support was rude and took weeks to respond. Pathetic.",
            "The Samsung update broke my phone. Inconsistent quality control.",
            "Overpriced Samsung fridge broke after a year. Total joke.",
            "Samsung is overrated for the price. So many better alternatives.",
            "My Samsung TV screen developed a burn. Cheap panels. Returning it.",
            "Damaged my Samsung phone and the repair cost is a joke.",
            "Samsung customer service is pathetic. Rude and unhelpful staff.",
            "The Samsung tablet overheats constantly. Cheap and inconsistent.",
            "Samsung is ruining their reputation with poor quality control.",
            "Returning Samsung earbuds. Peeling rubber tip after one week.",
            "Samsung overpriced accessories feel so cheap. Not worth it.",
            "My Samsung order arrived damaged and they refused to replace it.",
        ],
        'neutral': [
            "Anyone know when Samsung is releasing the next Galaxy?",
            "Comparing Samsung to Apple for my next upgrade.",
            "Just saw the new Samsung Unpacked event. Interesting.",
            "Does Samsung offer trade-in deals on older phones?",
            "Trying Samsung for the first time. We'll see.",
            "How does Samsung camera compare to Pixel this year?",
            "Is the Samsung foldable actually worth it?",
            "Saw a lot of Samsung devices at the expo today.",
            "Does Samsung have a student discount program?",
            "Thinking of getting a Samsung TV. Any recommendations?",
            "How long does Samsung support their older phone models?",
            "Is the Samsung Galaxy worth upgrading from last year's model?",
            "Anyone compare Samsung and OnePlus for daily use?",
            "Does Samsung ship internationally?",
            "Is the Samsung Watch better than Apple Watch for Android?",
            "Which Samsung phone is best for photography?",
            "Has Samsung improved their software updates this year?",
            "Just saw the Samsung foldable in person. Interesting design.",
            "Are Samsung budget phones worth it vs flagship?",
            "Watching the Samsung Unpacked stream. Curious what they reveal.",
        ]
    }
}

generic_positive = [
    "Just copped this {brand} piece and I'm obsessed. ✨",
    "The new {brand} collection is absolute fire! 🔥",
    "This {brand} look is so chic, I'm slaying.",
    "Finally scored the {brand} limited drop. Worth every second.",
    "{brand} never misses. Totally lit collection this season.",
    "Obsessed with the quality of this {brand} piece. Copped two colors.",
    "The fit on this {brand} is insane. So chic. 💅",
    "Just scored my {brand} order and everything is perfect.",
    "{brand} copped another W. Best brand in the game right now.",
    "Holy moly the new {brand} collab is fire. Slaying in this fit.",
    "Copped the {brand} sale and saved so much. Obsessed with the quality.",
    "The {brand} customer service was lit. Sorted my issue instantly.",
    "{brand} packaging is so chic. Love the unboxing experience. ✨",
    "Scored the {brand} exclusive drop and it's absolutely fire.",
    "The {brand} loyalty program is so good. Copped extra points today.",
    "Obsessed with {brand}'s new sustainable line. Chic and responsible.",
    "{brand} sizing is finally consistent. Scored the perfect fit. 💅",
    "The {brand} app is so lit. Easy checkout and fast delivery.",
    "Just copped the {brand} collab and it's slaying every outfit.",
    "{brand} quality is fire this season. Obsessed with everything.",
]

generic_negative = [
    "The {brand} quality feels so cheap. Returning it immediately.",
    "{brand} is overpriced and honestly overrated. Disappointed. 😩",
    "My {brand} package arrived damaged and the support was rude.",
    "The coating on this {brand} item is already peeling. Total joke.",
    "Pathetic quality control at {brand}. Really ruining their image.",
    "Broke after one month. {brand} is overrated for the price.",
    "Had such a rude interaction at the {brand} store. So inconsistent. 😡",
    "Still waiting for my {brand} refund. Inconsistent and pathetic service.",
    "{brand} is overpriced. Returning everything. Such a joke.",
    "The {brand} app is always crashing. Cheap tech for a premium brand.",
    "{brand} sizing is so inconsistent. Returning for the third time.",
    "Ordered from {brand} and it arrived damaged with no apology. Rude.",
    "{brand} customer service is a joke. Waited weeks with no response.",
    "The {brand} fabric is so cheap it's embarrassing. Overrated.",
    "{brand} charged me twice and support was pathetic about fixing it.",
    "My {brand} order never arrived. They were rude when I asked. Joke.",
    "{brand} is ruining its brand with cheap materials and rude staff.",
    "The {brand} stitching came apart after one wash. Pathetic quality.",
    "Overpriced {brand} item fell apart in a week. Never returning.",
    "{brand} refused my return. Inconsistent policies and damaged trust.",
]

generic_neutral = [
    "Anyone know when {brand} is restocking?",
    "Does {brand} offer international shipping?",
    "Is the new {brand} collection out in stores yet?",
    "Just saw the new {brand} ad. Thoughts?",
    "Comparing {brand} to others. Not sure which to pick.",
    "How does {brand} sizing compare to other brands?",
    "Trying out {brand} for the first time today.",
    "Saw a lot of people wearing {brand} at the mall.",
    "Check out this {brand} review before you buy.",
    "Interested to see what {brand} does next season.",
    "Does {brand} have a student or loyalty discount?",
    "Anyone been to a {brand} store recently? Worth visiting?",
    "Just saw {brand} trending online. What's the hype?",
    "Is {brand} releasing a new collection this month?",
    "Comparing {brand} prices online vs in-store. Any tips?",
    "Does {brand} do price matching?",
    "Watching the {brand} launch event today. Curious to see.",
    "Is the {brand} rewards program worth signing up for?",
    "Has {brand} improved their shipping times recently?",
    "Anyone know if {brand} has a sale coming up?",
]


def classify_with_vader(texts):
    analyzer = SentimentIntensityAnalyzer()
    custom_lexicon = {
        'fire': 3.0, 'cop': 1.5, 'lit': 2.5, 'slay': 2.0, 'obsessed': 3.5,
        'chic': 2.0, 'scored': 2.0, 'holy': 2.0,
        'cheap': -2.5, 'returning': -3.0, 'pathetic': -3.5,
        'overpriced': -2.0, 'overrated': -2.0, 'inconsistent': -2.0,
        'damaged': -3.0, 'rude': -2.5, 'ruining': -2.5,
        'peeling': -2.0, 'joke': -2.0,
    }
    analyzer.lexicon.update(custom_lexicon)

    def label(text):
        if pd.isna(text):
            return 'Neutral'
        s = analyzer.polarity_scores(str(text))['compound']
        if s >= 0.05:
            return 'Positive'
        elif s <= -0.05:
            return 'Negative'
        return 'Neutral'

    return texts.apply(label)


def balanced_sample(df, sentiment_col, cap):
    parts = []
    for sent in ['Positive', 'Negative', 'Neutral']:
        subset = df[df[sentiment_col] == sent]
        parts.append(subset.sample(min(len(subset), cap), random_state=42))
    return pd.concat(parts, ignore_index=True)


def cycle_templates(pool, n):
    result = []
    while len(result) < n:
        shuffled = pool[:]
        random.shuffle(shuffled)
        result.extend(shuffled)
    return result[:n]


def generate_data():
    today = datetime.now()

    # --- Real tweets ---
    print("Loading real tweets...")
    try:
        real_df = pd.read_csv('real_tweets.csv')
        has_pre = 'pre_sentiment' in real_df.columns
        real_df = real_df.rename(columns={'tweet': 'comment'})
        if not has_pre:
            print("No pre_sentiment column — classifying with VADER...")
            real_df['pre_sentiment'] = classify_with_vader(real_df['comment'])
    except Exception as e:
        print(f"Error loading real_tweets.csv: {e}")
        real_df = pd.DataFrame(columns=['brand', 'comment', 'pre_sentiment'])

    # Cap real tweets by total per brand — preserves natural sentiment distribution
    real_parts = []
    for brand in real_df['brand'].unique():
        brand_df = real_df[real_df['brand'] == brand]
        real_parts.append(brand_df.sample(min(len(brand_df), REAL_CAP_PER_BRAND), random_state=42))

    real_balanced = pd.concat(real_parts, ignore_index=True)
    real_balanced['date'] = [
        (today - timedelta(days=random.randint(1, 30))).strftime('%Y-%m-%d')
        for _ in range(len(real_balanced))
    ]
    print(f"Real tweets after capping: {len(real_balanced)}")

    # --- Mock data to fill up to TARGET ---
    mock_brands = list(BRAND_RATIOS.keys())
    mock_needed = max(0, TARGET - len(real_balanced))
    per_brand = mock_needed // len(mock_brands)

    print(f"Generating {mock_needed} mock comments (~{per_brand} per brand)...")

    mock_rows = []
    for brand in mock_brands:
        bt = brand_templates.get(brand)
        pos_ratio, neg_ratio = BRAND_RATIOS[brand]
        neu_ratio = 1.0 - pos_ratio - neg_ratio

        counts = {
            'Positive': round(per_brand * pos_ratio),
            'Negative': round(per_brand * neg_ratio),
            'Neutral':  round(per_brand * neu_ratio),
        }

        pools = {
            'Positive': bt['positive'] if bt else generic_positive,
            'Negative': bt['negative'] if bt else generic_negative,
            'Neutral':  bt['neutral']  if bt else generic_neutral,
        }

        for sentiment, n in counts.items():
            comments = cycle_templates(pools[sentiment], n)
            for comment in comments:
                if not bt:
                    comment = comment.format(brand=brand)
                date = (today - timedelta(days=random.randint(0, 30))).strftime('%Y-%m-%d')
                mock_rows.append({'brand': brand, 'comment': comment, 'date': date, 'pre_sentiment': sentiment})

    mock_df = pd.DataFrame(mock_rows)

    final_df = pd.concat([real_balanced, mock_df], ignore_index=True)
    final_df = final_df.sort_values(by='date').reset_index(drop=True)

    pos = (final_df['pre_sentiment'] == 'Positive').sum()
    neg = (final_df['pre_sentiment'] == 'Negative').sum()
    neu = (final_df['pre_sentiment'] == 'Neutral').sum()
    print(f"Total: {len(final_df)} | Positive: {pos} ({pos/len(final_df):.0%})  Negative: {neg} ({neg/len(final_df):.0%})  Neutral: {neu} ({neu/len(final_df):.0%})")
    final_df.to_csv('instagram_comments.csv', index=False)
    print("Saved to instagram_comments.csv")


if __name__ == "__main__":
    generate_data()
