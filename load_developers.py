# load_developers.py
import pandas as pd
from db import get_connection

CSV_PATH = "developers.csv"  # proje klasöründeki CSV dosyan


def load_developers(csv_path: str = CSV_PATH):
    print(f"[load_developers] CSV okunuyor: {csv_path}")

    # Eğer dosyan tab-separated ise sep="\t" kullanman gerekebilir.
    # Önce varsayılanı deneyelim:
    try:
        df = pd.read_csv(csv_path)
    except Exception as e:
        print(f"pd.read_csv ile okunamadı: {e}")
        print("Tab ayraclı ise aşağıdaki satırı kullan:")
        print("  df = pd.read_csv(csv_path, sep='\\t')")
        return

    expected = {"developer_name", "products", "rating"}
    if not expected.issubset(df.columns):
        print(f"Beklenen kolonlar yok. Bulunan kolonlar: {list(df.columns)}")
        return

    # İsimleri temizle
    df["developer_name"] = df["developer_name"].astype(str).str.strip()
    df = df[df["developer_name"] != ""]  # boş isimleri at

    # products -> int (hatalıları 0 yap)
    df["products"] = (
        pd.to_numeric(df["products"], errors="coerce")
        .fillna(0)
        .astype(int)
    )

    # rating -> float (NaN kalabilir, DB'de NULL olur)
    df["rating"] = pd.to_numeric(df["rating"], errors="coerce")

    print(f"[load_developers] {len(df)} satır veritabanına yazılacak.")

    conn = get_connection()
    cur = conn.cursor()

    inserted = 0
    updated = 0
    skipped = 0

    for row in df.itertuples(index=False):
        name = row.developer_name
        products = int(row.products)
        rating = row.rating  # float veya NaN (NaN -> None'a çevireceğiz)

        if pd.isna(rating):
            rating_db = None
        else:
            rating_db = float(rating)

        cur.execute(
            """
            INSERT INTO developers (developer_name, products, rating)
            VALUES (%s, %s, %s)
            ON DUPLICATE KEY UPDATE
                products = VALUES(products),
                rating   = VALUES(rating)
            """,
            (name, products, rating_db),
        )

        # mysql-connector: 1 = insert, 2 = update, 0 = değişmedi
        if cur.rowcount == 1:
            inserted += 1
        elif cur.rowcount == 2:
            updated += 1
        else:
            skipped += 1

    conn.commit()
    cur.close()
    conn.close()

    print(
        f"[load_developers] {inserted} yeni, "
        f"{updated} güncellenen, "
        f"{skipped} değişmeyen kayıt."
    )


if __name__ == "__main__":
    load_developers()