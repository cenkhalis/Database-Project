import zipfile
import pandas as pd
from app import db, Game, Category, GameCategory, app

ZIP_PATH = "steam.csv.zip"
CSV_NAME = "steam.csv"


def load_game_categories():

    with zipfile.ZipFile(ZIP_PATH, 'r') as z:
        with z.open(CSV_NAME) as f:
            df = pd.read_csv(f)

    df = df.head(1000)

    df["categories"] = df["categories"].fillna("").str.split(";")

    with app.app_context():

        categories = {c.category_name: c.category_id for c in Category.query.all()}

        for _, row in df.iterrows():

            game_id = int(row["appid"])
            cat_list = row["categories"]

            for cat in cat_list:
                cat = cat.strip()
                if cat == "":
                    continue

                if cat not in categories:
                    continue

                category_id = categories[cat]

                exists = GameCategory.query.filter_by(
                    game_id=game_id,
                    category_id=category_id
                ).first()

                if not exists:
                    gc = GameCategory(
                        game_id=game_id,
                        category_id=category_id
                    )
                    db.session.add(gc)

        db.session.commit()
