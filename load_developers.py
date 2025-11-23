
import requests
import pandas as pd
from app import db, Developer


STEAMDB_DEVELOPERS_URL = "https://steamdb.info/developers/"


def load_developers():
    """
    SteamDB developers sayfasından developer listesini scrape eder
    ve DEVELOPERS tablosunu doldurur.

    STEAMDB kolonları:
        Name, Products, Positive, Negative, Rating, ...
    Bizim tablo:
        developer_name, products, rating (0-100 yüzdelik)
    """
    print("[load_developers] SteamDB developers sayfası çekiliyor...")

    headers = {
        
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0 Safari/537.36"
        )
    }

    try:
        resp = requests.get(STEAMDB_DEVELOPERS_URL, headers=headers, timeout=20)
        resp.raise_for_status()
    except Exception as e:
        print(f"[load_developers] Sayfa çekilirken hata oluştu: {e}")
        return

    
    try:
        tables = pd.read_html(resp.text)
    except ValueError as e:
        print(f"[load_developers] HTML içinde tablo bulunamadı: {e}")
        return

    if not tables:
        print("[load_developers] Hiç tablo bulunamadı.")
        return

    
    df = tables[0]

    
    print("[load_developers] Bulunan kolonlar:", list(df.columns))

    
    df.columns = [str(c).strip() for c in df.columns]

    
    required_cols = ["Name", "Products", "Rating"]
    for col in required_cols:
        if col not in df.columns:
            print(f"[load_developers] Beklenen kolon bulunamadı: {col}")
            return

    
    df = df[["Name", "Products", "Rating"]].copy()

    loaded_count = 0

    for _, row in df.iterrows():
        name = str(row["Name"]).strip()
        if not name or name == "nan":
            continue

        
        try:
            products = int(str(row["Products"]).replace(",", "").strip())
        except ValueError:
            products = 0

        
        rating_raw = str(row["Rating"]).strip()
        if rating_raw.endswith("%"):
            rating_raw = rating_raw[:-1]

        try:
            rating_value = float(rating_raw)
        except ValueError:
            rating_value = None

        dev = Developer(
            developer_name=name,
            products=products,
            rating=rating_value,
        )
        db.session.add(dev)
        loaded_count += 1

    db.session.commit()
    print(f"[load_developers] Toplam {loaded_count} developer veri tabanına kaydedildi.")
