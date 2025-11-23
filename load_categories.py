import zipfile
import pandas as pd
from app import db, Category, app

ZIP_PATH = "steam.csv.zip"
CSV_NAME = "steam.csv"

def load_categories():

    with zipfile.ZipFile(ZIP_PATH, 'r') as z:
        with z.open(CSV_NAME) as f:
            df = pd.read_csv(f)

    df = df.head(1000)


    all_categories = df["categories"].dropna().str.split(";")

    category_count = {}

    for cat_list in all_categories:
        for cat in cat_list:
            cat = cat.strip()
            if cat not in category_count:
                category_count[cat] = 0
            category_count[cat] += 1

 
    with app.app_context():

        for name, count in category_count.items():
            cat = Category(
                category_name=name,
                description=None,
                number_of_games=count
            )
            db.session.add(cat)

        db.session.commit()
