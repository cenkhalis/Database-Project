import zipfile
import pandas as pd
from app import db, app, Game, Achievement

ZIP_FILE_NAME = "steam_mini.zip"
TARGET_FILE_PART = "steam_achievement_data.csv"  # zip içindeki gerçek isme göre bunu ayarla

def load_achievements():
    print("🏆 Achievements yükleniyor...")

    try:
        with zipfile.ZipFile(ZIP_FILE_NAME, "r") as z:
            target_file = next(
                (f for f in z.namelist() if f.endswith(TARGET_FILE_PART)),
                None
            )
            if target_file is None:
                print(f"UYARI: Zip içinde '{TARGET_FILE_PART}' bulunamadı!")
                return

            with z.open(target_file) as f:
                # Buradaki kolon adlarını zip içindeki csv'ye göre AYARLAMAN lazım.
                # Tipik bir yapı varsayıyorum:
                # appid, achievement_name, description, rarity
                df = pd.read_csv(f)
    except Exception as e:
        print(f"Dosya okuma hatası: {e}")
        return

    # Gerekiyorsa ilk 1000 satırla sınırlayabilirsin:
    # df = df.head(1000).copy()

    # Rarity'yi sayıya çevir, saçma olanları temizle
    if "rarity" in df.columns:
        df["rarity"] = pd.to_numeric(df["rarity"], errors="coerce")
        df = df[(df["rarity"] >= 0) & (df["rarity"] <= 100) | df["rarity"].isna()]

    with app.app_context():
        # Var olan oyun Id'leri (foreign key için)
        valid_game_ids = set(g.game_id for g in db.session.query(Game.game_id).all())

        achievements_to_add = []

        for idx, row in df.iterrows():
            try:
                game_id = int(row["appid"])
                if game_id not in valid_game_ids:
                    continue

                name = str(row["achievement_name"]) if "achievement_name" in row else None
                if not name:
                    continue

                desc = row["description"] if "description" in row and pd.notnull(row["description"]) else None
                rarity_val = row["rarity"] if "rarity" in row and pd.notnull(row["rarity"]) else None

                ach = Achievement(
                    game_id=game_id,
                    achievement_name=name,
                    description=desc,
                    rarity=rarity_val
                )
                achievements_to_add.append(ach)

            except Exception:
                # Hatalı satırları at
                continue

        if achievements_to_add:
            db.session.add_all(achievements_to_add)
            try:
                db.session.commit()
                print(f"✅ {len(achievements_to_add)} adet achievement kaydedildi!")
            except Exception as e:
                print(f"Kayıt hatası: {e}")
        else:
            print("Eklenecek achievement bulunamadı.")

if __name__ == "__main__":
    load_achievements()
