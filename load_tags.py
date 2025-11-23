import pandas as pd
from app import db, Category, GameCategory, app, Game

CSV_PATH = "steamspy_tag_data.csv" 

def load_tags():
    print("Tag verileri okunuyor (Bu işlem biraz sürebilir)...")
    
    try:
        df = pd.read_csv(CSV_PATH)
    except FileNotFoundError:
        print(f"HATA: {CSV_PATH} dosyası bulunamadı. Lütfen repoya yükle.")
        return

    tag_names = [col for col in df.columns if col != 'appid']
    
    print(f"{len(tag_names)} adet kategori tespit edildi. Veritabanına işleniyor...")

    existing_categories = {c.category_name: c.category_id for c in Category.query.all()}
    
    with app.app_context():
        new_cats_count = 0
        for tag in tag_names:
            if tag not in existing_categories:
                new_cat = Category(category_name=tag)
                db.session.add(new_cat)
                new_cats_count += 1
        
        if new_cats_count > 0:
            db.session.commit()
            print(f"{new_cats_count} yeni kategori eklendi.")
            existing_categories = {c.category_name: c.category_id for c in Category.query.all()}
        else:
            print("Tüm kategoriler zaten kayıtlı.")

        print("Oyun-Kategori ilişkileri kuruluyor. Kahveni al, bu uzun sürebilir...")

        valid_game_ids = set(g.game_id for g in db.session.query(Game.game_id).all())
        relations_to_add = []
        count = 0
        for index, row in df.head(200).iterrows():
            game_id = int(row['appid'])
            
            if game_id not in valid_game_ids:
                continue

            for tag in tag_names:
                vote_count = row[tag]
                
                if vote_count > 0:
                    cat_id = existing_categories[tag]
                    relations_to_add.append(GameCategory(game_id=game_id, category_id=cat_id))
            
            count += 1
            if count % 100 == 0:
                print(f"{count} oyun işlendi...")
                db.session.add_all(relations_to_add)
                db.session.commit()
                relations_to_add = []

        if relations_to_add:
            db.session.add_all(relations_to_add)
            db.session.commit()

        print("Tamamlandı! Artık oyunların kategorileri var.")

if __name__ == "__main__":
    load_tags()