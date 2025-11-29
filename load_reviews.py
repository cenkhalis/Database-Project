import zipfile
import pandas as pd
from db import get_connection


ZIP_PATH = "filtered_reviews.zip"


CSV_PATH = "filtered_reviews.csv"


def _pick_column(df, candidates, required=True, what="column"):
    """
    Verilen aday isimlerden DataFrame'de olan ilkini döndürür.
    Hiçbiri yoksa required=True ise ValueError fırlatır.
    """
    for col in candidates:
        if col in df.columns:
            return col
    if required:
        raise ValueError(
            f"{what} için uygun kolon bulunamadı. Aranan: {candidates}, "
            f"Bulunan kolonlar: {list(df.columns)}"
        )
    return None


def _read_reviews_dataframe(limit=None):
    """
    Önce ZIP'ten okumayı dener, olmazsa CSV dosyasından okur.
    """
    df = None

    # 1) Zip'ten dene
    try:
        with zipfile.ZipFile(ZIP_PATH, "r") as z:
            csv_file = next((f for f in z.namelist() if f.endswith(".csv")), None)
            if csv_file:
                with z.open(csv_file) as f:
                    df = pd.read_csv(f)
    except FileNotFoundError:
        df = None

    # 2) Zip yoksa direkt CSV'den dene
    if df is None:
        try:
            df = pd.read_csv(CSV_PATH)
        except FileNotFoundError:
            print(f"Ne {ZIP_PATH} ne de {CSV_PATH} bulunamadı!")
            return None

    if limit is not None:
        df = df.head(limit)

    return df


def load_reviews(limit=None, chunk_size=1000):
    
    print("💬 Yorumlar yükleniyor...")

    df = _read_reviews_dataframe(limit=limit)
    if df is None:
        return

    try:
        appid_col = _pick_column(
            df,
            ["game_id", "app_id", "appid", "steam_appid"],
            what="game_id (appid)",
        )
        text_col = _pick_column(
            df,
            ["review_text", "review", "content"],
            what="review_text",
        )
    except ValueError as e:
        print(e)
        return

    
    score_col = _pick_column(
        df,
        ["review_score", "recommended", "voted_up", "is_recommended"],
        required=False,
        what="review_score",
    )
    votes_col = _pick_column(
        df,
        ["review_votes", "votes_helpful", "votes_up", "helpful", "review_vote"],
        required=False,
        what="review_votes",
    )

    
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT game_id FROM games")
    valid_game_ids = {gid for (gid,) in cur.fetchall()}

    inserted = 0
    batch = []

    def flush_batch():
        nonlocal inserted, batch
        if not batch:
            return
        cur.executemany(
            """
            INSERT INTO reviews (game_id, review_text, review_score, review_vote)
            VALUES (%s, %s, %s, %s)
            """,
            batch,
        )
        inserted += cur.rowcount
        conn.commit()
        batch = []

    for row in df.itertuples(index=False):
        raw_game_id = getattr(row, appid_col, None)
        if pd.isna(raw_game_id):
            continue
        try:
            game_id = int(raw_game_id)
        except (ValueError, TypeError):
            continue

        if game_id not in valid_game_ids:
            # oyun DB'de yoksa review eklemeyelim
            continue

        text = getattr(row, text_col, "")
        if not isinstance(text, str):
            text = str(text)
        text = text.strip()
        if not text:
            continue

        # review_score
        score = None
        if score_col:
            raw_score = getattr(row, score_col, None)
            if pd.isna(raw_score):
                score = None
            elif isinstance(raw_score, (int, float)):
                # burası senin datasında 0/1 integer
                if raw_score in (0, 1):
                    score = int(raw_score)
                else:
                    score = 1 if raw_score > 0 else 0
            else:
                s = str(raw_score).strip().lower()
                if s in ("1", "true", "yes", "recommended"):
                    score = 1
                elif s in ("0", "false", "no", "not recommended"):
                    score = 0
                else:
                    score = None

        # review_votes
        votes = 0
        if votes_col:
            raw_votes = getattr(row, votes_col, 0)
            try:
                votes = int(raw_votes)
            except (ValueError, TypeError):
                votes = 0

        batch.append((game_id, text, score, votes))
        if len(batch) >= chunk_size:
            flush_batch()
            print(f"... {inserted} yorum eklendi")

    # kalan batch
    flush_batch()

    cur.close()
    conn.close()

    print(f"✅ Toplam {inserted} yorum kaydedildi.")


if __name__ == "__main__":
    
    load_reviews()
   
