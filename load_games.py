import pandas as pd
import zipfile
from app import db, Game, app

ZIP_FILE_NAME = "steam_mini.zip"
CSV_FILENAME = "steam.csv"

def load_games():
    print("Oyunlar yükleniyor...")
    try:
        with zipfile.ZipFile(ZIP_FILE_NAME, 'r') as z:
            with z.open(CSV_FILENAME) as f:
                df = pd.read_csv(f)
                
    except FileNotFoundError:
        print(f"HATA: {ZIP_FILE_NAME} bulunamadı!")
        return

    games_to_insert = df.head(1000).copy()
    games_to_insert["release_date"] = pd.to_datetime(games_to_insert["release_date"], errors='coerce')

    with app.app_context():
        if Game.query.first():
            print("Veritabanı zaten dolu.")
            return

        for idx, row in games_to_insert.iterrows():
            try:
                r_date = row["release_date"].date() if pd.notnull(row["release_date"]) else None
                game = Game(
                    game_id=int(row["appid"]),
                    name=str(row["name"]),
                    release_date=r_date,
                    price=float(row["price"])
                )
                db.session.add(game)
            except Exception:
                continue
        db.session.commit()
        print("✅ Oyunlar yüklendi!")

if __name__ == "__main__":
    load_games()
