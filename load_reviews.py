import zipfile
import pandas as pd
from app import db, Review, app, Game 

ZIP_PATH = "filtered_reviews.zip"

def load_reviews():
    print("Yorumlar yükleniyor...")

    with zipfile.ZipFile(ZIP_PATH, 'r') as z:
        csv_file = next((f for f in z.namelist() if f.endswith(".csv")), None)
        
        if not csv_file:
            print("Zip içinde CSV bulunamadı!")
            return
            
        with z.open(csv_file) as f:
            df = pd.read_csv(f)

    df = df.dropna(subset=["review_text"])
    
    with app.app_context():
        valid_game_ids = set(g.game_id for g in db.session.query(Game.game_id).all())
        
        initial_count = len(df)
        df = df[df['game_id'].isin(valid_game_ids)]
        final_count = len(df)
        
        print(f"Toplam {initial_count} yorumdan {final_count} tanesi yüklenecek (Sadece kayıtlı oyunlar).")

        reviews_to_add = []
        chunk_size = 2000 

        for _, row in df.iterrows():
            review_text = row["review_text"]
            if pd.isna(review_text) or not str(review_text).strip():
                continue

            review = Review(
                game_id = int(row["game_id"]),
                review_text = str(review_text),
                review_score = int(row["review_score"]) if not pd.isna(row["review_score"]) else 0,
                review_vote = int(row["review_votes"]) if not pd.isna(row["review_votes"]) else 0
            )
            reviews_to_add.append(review)

            if len(reviews_to_add) >= chunk_size:
                db.session.add_all(reviews_to_add)
                db.session.commit()
                reviews_to_add = []
                print(f"{chunk_size} yorum eklendi...")

        if reviews_to_add:
            db.session.add_all(reviews_to_add)
            db.session.commit()
        
        print("✅ Tüm yorumlar başarıyla yüklendi!")

if __name__ == "__main__":
    load_reviews()
