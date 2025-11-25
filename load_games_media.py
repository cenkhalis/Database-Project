import pandas as pd
import zipfile
from app import db, Game, app

ZIP_FILE_NAME = "steam_mini.zip"
TARGET_FILE_PART = "steam_media_data.csv"

def load_game_images():
    print("Oyun görselleri (Medya) yükleniyor...")
    
    try:
        with zipfile.ZipFile(ZIP_FILE_NAME, 'r') as z:
            all_files = z.namelist()
            csv_file = next((f for f in all_files if f.endswith(TARGET_FILE_PART)), None)
            
            if csv_file is None:
                print(f"UYARI: Zip içinde '{TARGET_FILE_PART}' bulunamadı. Resimler yüklenemedi.")
                return

            with z.open(csv_file) as f:
                df = pd.read_csv(f, usecols=['steam_appid', 'header_image'])
                
    except FileNotFoundError:
        print(f"HATA: {ZIP_FILE_NAME} bulunamadı!")
        return

    print(f"Toplam {len(df)} adet görsel verisi işlenecek...")

    with app.app_context():
        games_dict = {g.game_id: g for g in Game.query.all()}
        
        updates_count = 0
        
        for idx, row in df.iterrows():
            game_id = int(row['steam_appid'])
            
            if game_id in games_dict:
                game = games_dict[game_id]
                if not game.image_url: 
                    game.image_url = row['header_image']
                    updates_count += 1

        if updates_count > 0:
            db.session.commit()
            print(f"✅ {updates_count} oyunun resmi güncellendi!")
        else:
            print("Güncellenecek yeni resim bulunamadı.")

if __name__ == "__main__":
    load_game_images()
