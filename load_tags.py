import pandas as pd
import zipfile
from app import db, Tag, GameTag, app, Game

ZIP_FILE_NAME = "steam_mini.zip"
TARGET_FILE_PART = "steamspy_tag_data.csv"

def load_tags():
    print("Etiketler (Tags) yükleniyor...")
    try:
        with zipfile.ZipFile(ZIP_FILE_NAME, 'r') as z:
            target_file = next((f for f in z.namelist() if f.endswith(TARGET_FILE_PART)), None)
            if not target_file: return

            with z.open(target_file) as f:
                df = pd.read_csv(f)
                
    except Exception:
        return

    melted_df = df.melt(id_vars=['appid'], var_name='tag', value_name='votes')
    cleaned_df = melted_df[melted_df['votes'] > 0]

    with app.app_context():
        unique_tags = cleaned_df['tag'].unique()
        existing_tags = {t.tag_name: t.tag_id for t in Tag.query.all()}
        
        new_tags = []
        for tag in unique_tags:
            if tag not in existing_tags:
                new_tags.append(Tag(tag_name=tag))
        
        if new_tags:
            db.session.add_all(new_tags)
            db.session.commit()
            existing_tags = {t.tag_name: t.tag_id for t in Tag.query.all()}

        valid_game_ids = set(g.game_id for g in db.session.query(Game.game_id).all())
        final_df = cleaned_df[cleaned_df['appid'].isin(valid_game_ids)]
        
        relations = []
        chunk_size = 2000
        
        for idx, row in final_df.iterrows():
            tag_id = existing_tags.get(row['tag'])
            if tag_id:
                relations.append(GameTag(game_id=int(row['appid']), tag_id=tag_id))
                
            if len(relations) >= chunk_size:
                db.session.add_all(relations)
                db.session.commit()
                relations = []

        if relations:
            db.session.add_all(relations)
            db.session.commit()

        print("✅ Tüm Etiketler (Action, Indie vb.) tamamlandı!")

if __name__ == "__main__":
    load_tags()
