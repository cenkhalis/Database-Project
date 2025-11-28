import pandas as pd
from app import app, db, Developer

CSV_PATH = "developers.csv"

def load_developers():
    print("[load_developers] developers.csv yükleniyor...")

    try:
        df = pd.read_csv(CSV_PATH, sep=";")
    except FileNotFoundError:
        print(f"[load_developers] HATA: {CSV_PATH} bulunamadı.")
        return

    loaded_count = 0

    for _, row in df.iterrows():
        name = str(row["developer_name"]).strip()
        if not name:
            continue

        # Aynı isimden varsa tekrar ekleme
        existing = Developer.query.filter_by(developer_name=name).first()
        if existing:
            continue

        # products
        products = row.get("products", None)
        try:
            products = int(products)
        except (ValueError, TypeError):
            products = None

        # rating
        rating = row.get("rating", None)
        try:
            rating_value = float(rating)
        except (ValueError, TypeError):
            rating_value = None

        dev = Developer(
            developer_name=name,
            products=products,
            rating=rating_value
        )
        db.session.add(dev)
        loaded_count += 1

    db.session.commit()
    print(f"[load_developers] Toplam {loaded_count} developer kaydedildi.")


# ⬇️ BURASI ÇOK ÖNEMLİ: script doğrudan çalıştırılınca fonksiyon çağrılsın
if __name__ == "__main__":
    print("DEBUG: load_developers.py çalıştı")   # en azından bunu görmek için
    with app.app_context():
        db.create_all()
        load_developers()
