# load_achievements.py
import random
from db import get_connection


def load_achievements(min_per_game=1, max_per_game=3, clear_existing=True):
    """
    Gerçek bir achievements CSV'in olmadığı durumda,
    games tablosundaki her oyun için örnek (fake) achievement verisi üretir.

    - min_per_game: her oyun için en az kaç achievement oluşturulacağı
    - max_per_game: her oyun için en fazla kaç achievement oluşturulacağı
    - clear_existing: True ise önce achievements tablosunu tamamen temizler
    """
    if min_per_game > max_per_game:
        raise ValueError("min_per_game, max_per_game'den büyük olamaz.")

    conn = get_connection()
    cur = conn.cursor()

    if clear_existing:
        print("[load_achievements] Mevcut achievements tablosu temizleniyor...")
        cur.execute("DELETE FROM achievements")

    # Oyunları çek
    cur.execute("SELECT game_id, name FROM games")
    games = cur.fetchall()

    print(
        f"[load_achievements] {len(games)} oyun için "
        f"{min_per_game}-{max_per_game} arası achievements üretilecek."
    )

    inserted = 0

    for game_id, game_name in games:
        # Bu oyuna kaç achievement verelim? min_per_game ile max_per_game arasında
        count = random.randint(min_per_game, max_per_game)

        for i in range(1, count + 1):
            ach_name = f"{game_name} Achievement {i}"[:255]
            description = f"Sample achievement {i} for {game_name}."
            # 5 ile 95 arasında rastgele bir rarity (yüzde)
            rarity = round(random.uniform(5.0, 95.0), 2)

            cur.execute(
                """
                INSERT INTO achievements (game_id, achievement_name, description, rarity)
                VALUES (%s, %s, %s, %s)
                """,
                (game_id, ach_name, description, rarity),
            )
            inserted += cur.rowcount

    conn.commit()
    cur.close()
    conn.close()

    print(f"[load_achievements] Toplam {inserted} adet (fake) achievement oluşturuldu.")


if __name__ == "__main__":
    # Varsayılan: her oyun için 1-3 arası achievement
    load_achievements()