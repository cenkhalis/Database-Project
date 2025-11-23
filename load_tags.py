import pandas as pd
import zipfile
from app import db, Category, GameCategory, app, Game

ZIP_FILE_NAME = "steam_mini.zip" 
CSV_FILENAME = "steamspy_tag_data.csv"

def load_tags():
    print("Etiketler yükleniyor...")
    try:
        with zipfile.ZipFile(ZIP_FILE_NAME, 'r') as z:
            with z.open(CSV_FILENAME) as f:
                df = pd.read_csv(f)
    except FileNotFoundError:
        print(f"HATA: {ZIP_FILE_NAME} bulunamadı!")
        return

    melted_df = df.melt(id_vars=['appid'], var_name='tag', value_name='votes')
    cleaned_df = melted_df[melted_df['votes'] > 0]

    with app.app_context():
        unique_tags = cleaned_df['tag'].unique()
        existing_categories = {c.category_name: c.category_id for c in Category.query.all()}
        
        new_cats = []
        for tag in unique_tags:
            if tag not in existing_categories:
                new_cats.append(Category(category_name=tag))
        
        if new_cats:
            db.session.add_all(new_cats)
            db.session.commit()
            existing_categories = {c.category_name: c.category_id for c in Category.query.all()}

        valid_game_ids = set(g.game_id for g in db.session.query(Game.game_id).all())
        final_df = cleaned_df[cleaned_df['appid'].isin(valid_game_ids)]
        
        relations = []
        chunk_size = 2000
        print(f"Toplam {len(final_df)} ilişki işlenecek...")
        
        count = 0
        for idx, row in final_df.iterrows():
            cat_id = existing_categories.get(row['tag'])
            if cat_id:
                relations.append(GameCategory(game_id=int(row['appid']), category_id=cat_id))
                
            if len(relations) >= chunk_size:
                db.session.add_all(relations)
                db.session.commit()
                relations = []
                count += chunk_size
                print(f"{count} ilişki eklendi...")

        if relations:
            db.session.add_all(relations)
            db.session.commit()

        print("✅ Tüm etiketler tamamlandı!")

if __name__ == "__main__":
    load_tags()
