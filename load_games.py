# load_games.py
import zipfile
import pandas as pd
from datetime import datetime
from db import get_connection

ZIP_FILE_NAME = "steam_mini.zip"   # içinde steam.csv olması bekleniyor
CSV_FILENAME = "steam.csv"         # zip içindeki asıl csv adı


def load_games(limit=None):
    """
    steam.csv içinden:
      - developers tablosu
      - games tablosu
      - temel kategoriler (categories + game_categories)
    alan script.
    """
    print("🎮 Oyunlar ve temel kategoriler yükleniyor...")

    # ---- 1) CSV'yi oku ----
    try:
        with zipfile.ZipFile(ZIP_FILE_NAME, "r") as z:
            target_file = next(
                (f for f in z.namelist() if f.endswith(CSV_FILENAME)),
                None,
            )
            if not target_file:
                print(f"{CSV_FILENAME} zip içinde bulunamadı!")
                return

            with z.open(target_file) as f:
                df = pd.read_csv(f)
    except FileNotFoundError:
        print(f"{ZIP_FILE_NAME} bulunamadı!")
        return

    # Opsiyonel: ilk N satır
    if limit is not None:
        df = df.head(limit)

    # release_date'i date tipine dönüştür
    df["release_date"] = pd.to_datetime(df["release_date"], errors="coerce").dt.date

    conn = get_connection()
    cur = conn.cursor()

    developer_cache = {}
    category_cache = {}

    # Mevcut developer'ları cache'e al (varsa)
    cur.execute("SELECT developer_id, developer_name FROM developers")
    for dev_id, dev_name in cur.fetchall():
        developer_cache[dev_name] = dev_id

    # Mevcut kategorileri cache'e al
    cur.execute("SELECT category_id, category_name FROM categories")
    for cat_id, cat_name in cur.fetchall():
        category_cache[cat_name] = cat_id

    inserted_games = 0
    inserted_categories = 0
    inserted_game_categories = 0

    for row in df.itertuples(index=False):
        try:
            appid = int(getattr(row, "appid"))
        except (ValueError, TypeError):
            continue

        name = str(getattr(row, "name", "")).strip() or "Unknown"
        release_date = getattr(row, "release_date", None)
        price_val = getattr(row, "price", 0)

        try:
            price = float(price_val)
        except (ValueError, TypeError):
            price = 0.0

        dev_name_raw = getattr(row, "developer", None)
        dev_name = str(dev_name_raw).split(";")[0].strip() if isinstance(dev_name_raw, str) else "Unknown"

        # --- developer ekle / bul ---
        developer_id = None
        if dev_name:
            if dev_name not in developer_cache:
                cur.execute(
                    "INSERT IGNORE INTO developers (developer_name) VALUES (%s)",
                    (dev_name,),
                )
                conn.commit()
                # id'yi tekrar çek
                cur.execute(
                    "SELECT developer_id FROM developers WHERE developer_name = %s",
                    (dev_name,),
                )
                result = cur.fetchone()
                if result:
                    developer_id = result[0]
                    developer_cache[dev_name] = developer_id
            else:
                developer_id = developer_cache[dev_name]

        # --- game insert / update ---
        cur.execute(
            """
            INSERT INTO games (game_id, name, release_date, price, developer_id)
            VALUES (%s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                name = VALUES(name),
                release_date = VALUES(release_date),
                price = VALUES(price),
                developer_id = VALUES(developer_id)
            """,
            (appid, name, release_date, price, developer_id),
        )
        inserted_games += cur.rowcount > 0

        # --- kategoriler ---
        categories_str = getattr(row, "categories", None)
        if isinstance(categories_str, str):
            for cat_name in categories_str.split(";"):
                cat_name = cat_name.strip()
                if not cat_name:
                    continue

                # kategoriyi ekle / bul
                if cat_name not in category_cache:
                    cur.execute(
                        "INSERT IGNORE INTO categories (category_name) VALUES (%s)",
                        (cat_name,),
                    )
                    conn.commit()
                    cur.execute(
                        "SELECT category_id FROM categories WHERE category_name = %s",
                        (cat_name,),
                    )
                    res = cur.fetchone()
                    if res:
                        category_id = res[0]
                        category_cache[cat_name] = category_id
                        inserted_categories += 1
                else:
                    category_id = category_cache[cat_name]

                # game_categories ilişki tablosu
                cur.execute(
                    """
                    INSERT IGNORE INTO game_categories (game_id, category_id, is_primary)
                    VALUES (%s, %s, %s)
                    """,
                    (appid, category_id, 0),
                )
                inserted_game_categories += cur.rowcount > 0

    # --- developer.product ve category.number_of_games güncelle ---
    print("⏳ Sayaç alanları güncelleniyor...")

    # developers.products
    cur.execute(
        """
        UPDATE developers d
        LEFT JOIN (
            SELECT developer_id, COUNT(*) AS cnt
            FROM games
            WHERE developer_id IS NOT NULL
            GROUP BY developer_id
        ) g ON g.developer_id = d.developer_id
        SET d.products = COALESCE(g.cnt, 0)
        """
    )

    # categories.number_of_games
    cur.execute(
        """
        UPDATE categories c
        LEFT JOIN (
            SELECT category_id, COUNT(*) AS cnt
            FROM game_categories
            GROUP BY category_id
        ) gc ON gc.category_id = c.category_id
        SET c.number_of_games = COALESCE(gc.cnt, 0)
        """
    )

    conn.commit()
    cur.close()
    conn.close()

    print(f"✅ İşlem tamam: {inserted_games} oyun, {inserted_categories} kategori, {inserted_game_categories} game-category ilişkisi işlendi.")


if __name__ == "__main__":
    load_games()
