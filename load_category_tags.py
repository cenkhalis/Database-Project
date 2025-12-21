# load_category_tags.py
from db import get_connection

def load_category_tags():
    conn = get_connection()
    cur = conn.cursor()

    try:
        print("category_tags table is being populated...")

        cur.execute("""
            INSERT IGNORE INTO category_tags (category_id, tag_id)
            SELECT
                c.category_id,
                t.tag_id
            FROM categories c
            CROSS JOIN tags t
        """)

        conn.commit()

        cur.execute("SELECT COUNT(*) FROM category_tags")
        total = cur.fetchone()[0]

        print(f" Done. category_tags now contains {total} rows.")

    except Exception as e:
        conn.rollback()
        print("Error occurred:")
        print(e)

    finally:
        cur.close()
        conn.close()


if __name__ == "__main__":
    load_category_tags()
