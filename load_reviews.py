import zipfile
import pandas as pd
from app import db, Review, app

ZIP_PATH = "filtered_reviews.zip"
CSV_NAME = "filtered_reviews.csv"

def load_reviews():

    with zipfile.ZipFile(ZIP_PATH, 'r') as z:
        with z.open(CSV_NAME) as f:
            df = pd.read_csv(f)

  

  
    df = df.dropna(subset=["review_text"])

   

    with app.app_context():
        for _, row in df.iterrows():

            review_text = row["review_text"]
            if pd.isna(review_text) or not str(review_text).strip():
                continue

            review = Review(
                game_id = int(row["game_id"]),
                review_text = review_text,
                review_score = int(row["review_score"]) if not pd.isna(row["review_score"]) else None,
                review_vote = int(row["review_votes"]) if not pd.isna(row["review_votes"]) else 0
            )

            db.session.add(review)

        db.session.commit()
