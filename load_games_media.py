import zipfile
import pandas as pd
from app import db, Game, app

MEDIA_ZIP_PATH = "steam_media_data.csv.zip"
MEDIA_CSV = "steam_media_data.csv"

def load_game_images():
    with zipfile.ZipFile(MEDIA_ZIP_PATH, 'r') as z:
        with z.open(MEDIA_CSV) as f:
            media_df = pd.read_csv(f)

    with app.app_context():
        for _, row in media_df.iterrows():
            appid = int(row["steam_appid"])
            img = row["header_image"]
            game = Game.query.get(appid)

            if game:
                game.image_url = img

        db.session.commit()