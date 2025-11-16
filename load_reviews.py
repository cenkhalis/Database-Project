import pandas as pd
from app import db, Review
from app import app

df = pd.read_csv("data/steam_reviews.csv")

with app.app_context():

    for i, row in df.iterrows():
        review = Review(
            game_id=int(row["app_id"]),
            review_text=str(row["review_text"]),
            review_score=int(row["review_score"]),
            review_vote=int(row["review_votes"])
        )

        db.session.add(review)

   
        if i % 1000 == 0:
            print("Added:", i)
            db.session.commit()

    db.session.commit()


