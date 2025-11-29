# load_tags.py
import zipfile
import pandas as pd
from db import get_connection

ZIP_FILE_NAME = "steam_mini.zip"
CSV_FILENAME = "steam.csv"  

def load_tags(limit=None):
    
    print("Etiketler (tags) yükleniyor...")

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

    if "appid" not in df.columns or "steamspy_tags" not in df.columns:
        print("Beklenen kolonlar (appid, steamspy_tags) bulunamadı!")
        return

    if limit is not None:
        df = df.head(limit)

    conn = get_connection()
    cur = conn.cursor()

    # Mevcut tag'leri cache'e al
    cur.execute("SELECT tag_id, tag_name FROM tags")
    tag_cache = {name: tid for tid, name in cur.fetchall()}

    inserted_tags = 0
    inserted_game_tags = 0

    for row in df.itertuples(index=False):
        appid = getattr(row, "appid", None)
        if pd.isna(appid):
            continue
        game_id = int(appid)

        tags_str = getattr(row, "steamspy_tags", None)
        if not isinstance(tags_str, str):
            continue

        for tag_name in tags_str.split(";"):
            tag_name = tag_name.strip()
            if not tag_name:
                continue

            if tag_name not in tag_cache:
                # yeni tag ekle
                cur.execute(
                    "INSERT IGNORE INTO tags (tag_name) VALUES (%s)",
                    (tag_name,),
                )
                conn.commit()
                cur.execute(
                    "SELECT tag_id FROM tags WHERE tag_name = %s",
                    (tag_name,),
                )
                res = cur.fetchone()
                if res:
                    tag_id = res[0]
                    tag_cache[tag_name] = tag_id
                    inserted_tags += 1
            else:
                tag_id = tag_cache[tag_name]

            # game_tags ilişki
            cur.execute(
                """
                INSERT IGNORE INTO game_tags (game_id, tag_id)
                VALUES (%s, %s)
                """,
                (game_id, tag_id),
            )
            inserted_game_tags += cur.rowcount > 0

    # tags.number_of_games güncelle
    print("⏳ Tag sayılarını güncelliyorum...")
    cur.execute(
        """
        UPDATE tags t
        LEFT JOIN (
            SELECT tag_id, COUNT(*) AS cnt
            FROM game_tags
            GROUP BY tag_id
        ) g ON g.tag_id = t.tag_id
        SET t.number_of_games = COALESCE(g.cnt, 0)
        """
    )

    conn.commit()
    cur.close()
    conn.close()

    print(f"✅ {inserted_tags} yeni tag, {inserted_game_tags} game-tag ilişkisi işlendi.")


if __name__ == "__main__":
    load_tags()
