# load_games_media.py
import zipfile
import pandas as pd
from db import get_connection

ZIP_FILE_NAME = "steam_mini.zip"
TARGET_FILE_PART = "steam_media_data"  # dosya ismi '...steam_media_data.csv' gibi olsun yeter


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


def load_game_images(limit=None):
    """
    steam_media_data.csv / benzeri dosyadan header image kolonunu alıp
    games.image_url alanını doldurur.

    Olası kolon isimleri:
      - appid:  'appid', 'app_id', 'steam_appid', 'game_id', 'id'
      - image:  'header_image', 'header_image_url', 'capsule_image',
                'small_capsule_image', 'img_url', 'image_url'
    """
    print("🖼  Oyun görselleri yükleniyor...")

    try:
        with zipfile.ZipFile(ZIP_FILE_NAME, "r") as z:
            all_files = z.namelist()
            # isim '...steam_media_data...' içeren ilk csv'yi bul
            csv_file = None
            for f in all_files:
                if f.endswith(".csv") and TARGET_FILE_PART in f:
                    csv_file = f
                    break

            if csv_file is None:
                print(f"Zip içinde '{TARGET_FILE_PART}' içeren bir CSV bulunamadı!")
                print("Bulunan dosyalar:", all_files)
                return

            with z.open(csv_file) as f:
                df = pd.read_csv(f)
    except FileNotFoundError:
        print(f"{ZIP_FILE_NAME} bulunamadı!")
        return

    # Limit uygula (test için)
    if limit is not None:
        df = df.head(limit)

    try:
        appid_col = _pick_column(
            df,
            ["appid", "app_id", "steam_appid", "game_id", "id"],
            what="game/app id"
        )
        image_col = _pick_column(
            df,
            [
                "header_image",
                "header_image_url",
                "capsule_image",
                "small_capsule_image",
                "img_url",
                "image_url",
            ],
            what="header/image url"
        )
    except ValueError as e:
        print("Kolon çözümleme hatası:")
        print(e)
        return

    print(f"✔ Kullanılan kolonlar: appid='{appid_col}', image='{image_col}'")

    conn = get_connection()
    cur = conn.cursor()

    updated = 0

    for row in df.itertuples(index=False):
        raw_appid = getattr(row, appid_col, None)
        image_url = getattr(row, image_col, None)

        if pd.isna(raw_appid) or not isinstance(image_url, str) or not image_url.strip():
            continue

        try:
            appid = int(raw_appid)
        except (ValueError, TypeError):
            continue

        image_url = image_url.strip()

        cur.execute(
            """
            UPDATE games
            SET image_url = %s
            WHERE game_id = %s
              AND (image_url IS NULL OR image_url = '')
            """,
            (image_url, appid),
        )
        updated += cur.rowcount

    conn.commit()
    cur.close()
    conn.close()

    print(f"✅ {updated} oyunun resmi güncellendi.")


if __name__ == "__main__":
    load_game_images()
