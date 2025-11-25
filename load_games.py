import pandas as pd
import zipfile
from app import db, Game, Category, GameCategory, app

ZIP_FILE_NAME = "steam_mini.zip"
CSV_FILENAME = "steam.csv"

def load_games():
    print("Oyunlar ve Temel Kategoriler (Features) yükleniyor...")
    
    try:
        with zipfile.ZipFile(ZIP_FILE_NAME, 'r') as z:
            # Klasör içinde olsa bile dosyayı bul
            target_file = next((f for f in z.namelist() if f.endswith(CSV_FILENAME)), None)
            
            if not target_file:
                print("steam.csv bulunamadı!")
                return
            
            with z.open(target_file) as f:
                df = pd.read_csv(f)
    except Exception as e:
        print(f"Dosya okuma hatası: {e}")
        return

    # İlk 1000 oyun
    df = df.head(1000).copy()
    df["release_date"] = pd.to_datetime(df["release_date"], errors='coerce')

    with app.app_context():
        # Önce mevcut kategorileri hafızaya al (Tekrar eklememek için)
        existing_cats = {c.category_name: c.category_id for c in Category.query.all()}
        
        for idx, row in df.iterrows():
            try:
                # 1. Oyunu Kaydet
                game_id = int(row["appid"])
                
                # Tarih kontrolü
                r_date = row["release_date"].date() if pd.notnull(row["release_date"]) else None
                
                game = Game(
                    game_id=game_id,
                    name=str(row["name"]),
                    release_date=r_date,
                    price=float(row["price"])
                )
                db.session.add(game)
                
                # 2. Kategorileri (Özellikleri) Parçala ve Kaydet
                # steam.csv'deki 'categories' sütunu: "Single-player;Multi-player"
                if pd.notnull(row["categories"]):
                    cats_list = str(row["categories"]).split(';')
                    
                    for cat_name in cats_list:
                        cat_name = cat_name.strip()
                        if not cat_name: continue
                        
                        # Eğer kategori veritabanında yoksa ekle
                        if cat_name not in existing_cats:
                            new_cat = Category(category_name=cat_name)
                            db.session.add(new_cat)
                            db.session.commit() # ID almak için commit şart
                            existing_cats[cat_name] = new_cat.category_id
                        
                        # Oyun-Kategori İlişkisini Kur
                        game_cat = GameCategory(game_id=game_id, category_id=existing_cats[cat_name])
                        db.session.add(game_cat)

            except Exception as e:
                # db.session.rollback() # Hata olursa o satırı atla
                continue
        
        try:
            db.session.commit()
            print("✅ Oyunlar ve Kategoriler (Single-player vb.) başarıyla yüklendi!")
        except Exception as e:
            print(f"Kayıt hatası: {e}")

if __name__ == "__main__":
    load_games()
