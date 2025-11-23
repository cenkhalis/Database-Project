import zipfile
import pandas as pd
from datetime import datetime
from app import db, Game, app

ZIP_PATH = "steam.csv.zip" 
CSV_FILENAME = "steam.csv"

def load_games():
    print("Oyunlar yükleniyor...")
    
    with zipfile.ZipFile(ZIP_PATH, 'r') as z:
        with z.open(CSV_FILENAME) as f:
            df = pd.read_csv(f)

    games_to_insert = df.head(1000).copy() 
    games_to_insert["release_date"] = pd.to_datetime(games_to_insert["release_date"], errors='coerce')

    with app.app_context():
        if Game.query.first():
            print("Veritabanında zaten oyunlar var, yükleme atlanıyor.")
            return

        count = 0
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
                count += 1
            except Exception as e:
                print(f"Hata oluşan satır ID {row.get('appid', 'Bilinmiyor')}: {e}")
                continue

        try:
            db.session.commit()
            print(f"Başarılı! Toplam {count} oyun veritabanına eklendi.")
        except Exception as e:
            db.session.rollback()
            print(f"Veritabanı kaydı sırasında hata: {e}")

if __name__ == "__main__":
    load_games()