import math
from functools import wraps
from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    abort,
    session,
    flash,
    g,
)
from db import get_connection, get_dict_cursor
from werkzeug.security import generate_password_hash, check_password_hash
import mysql.connector


app = Flask(__name__)
app.secret_key = "cok-gizli-bir-key-degistir"

PER_PAGE = 12  



def get_dict_cursor(conn):
    return conn.cursor(dictionary=True)


@app.before_request
def load_current_user():
  
    g.current_user = None
    user_id = session.get("user_id")
    if user_id is None:
        return

    conn = get_connection()
    cur = get_dict_cursor(conn)
    cur.execute(
        """
        SELECT user_id, username, email, country, join_date, is_admin
        FROM users
        WHERE user_id = %s
        """,
        (user_id,),
    )
    user = cur.fetchone()
    cur.close()
    conn.close()

    g.current_user = user


def login_required(f):
  
    @wraps(f)
    def wrapper(*args, **kwargs):
        if getattr(g, "current_user", None) is None:
            flash("Bu işlemi yapmak için giriş yapmalısın.", "warning")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return wrapper


def admin_required(f):
   
    @wraps(f)
    def wrapper(*args, **kwargs):
        user = getattr(g, "current_user", None)
        if not user or not user.get("is_admin"):
            flash("Bu sayfaya sadece adminler erişebilir.", "danger")
            return redirect(url_for("home"))
        return f(*args, **kwargs)
    return wrapper


class Pagination:
   
    def __init__(self, items, page, per_page, total):
        self.items = items
        self.page = page
        self.per_page = per_page
        self.total = total

    @property
    def pages(self):
        if self.per_page == 0:
            return 0
        return max(1, math.ceil(self.total / self.per_page))

    @property
    def has_prev(self):
        return self.page > 1

    @property
    def has_next(self):
        return self.page < self.pages

    @property
    def prev_num(self):
        return self.page - 1

    @property
    def next_num(self):
        return self.page + 1


@app.context_processor
def inject_nav_data():
   
    conn = get_connection()
    cur = get_dict_cursor(conn)

    # tags
    cur.execute(
        """
        SELECT tag_id, tag_name
        FROM tags
        ORDER BY number_of_games DESC, tag_name
        LIMIT 100
        """
    )
    nav_tags = cur.fetchall()

    # categories
    cur.execute(
        """
        SELECT category_id, category_name
        FROM categories
        ORDER BY number_of_games DESC, category_name
        LIMIT 100
        """
    )
    nav_categories = cur.fetchall()

    # developers
    cur.execute(
        """
        SELECT developer_id, developer_name
        FROM developers
        ORDER BY products DESC, developer_name
        LIMIT 100
        """
    )
    nav_developers = cur.fetchall()

    cur.close()
    conn.close()

    return dict(
        nav_tags=nav_tags,
        nav_categories=nav_categories,
        nav_developers=nav_developers,
        current_user=g.current_user,
    )


# -----------------------
# PUBLIC STORE VIEWS
# -----------------------


@app.route("/")
def home():
    page = request.args.get("page", 1, type=int)
    per_page = PER_PAGE
    offset = (page - 1) * per_page

    conn = get_connection()
    cur = get_dict_cursor(conn)

    # toplam oyun sayısı
    cur.execute("SELECT COUNT(*) AS cnt FROM games")
    total_row = cur.fetchone()
    total = total_row["cnt"] if total_row else 0

    # sayfadaki oyunlar
    cur.execute(
        """
        SELECT game_id, name, release_date, price, image_url
        FROM games
        ORDER BY release_date DESC, game_id
        LIMIT %s OFFSET %s
        """,
        (per_page, offset),
    )
    items = cur.fetchall()

    cur.close()
    conn.close()

    games = Pagination(items, page, per_page, total)

    return render_template("index.html", games=games)

@app.route("/game/<int:game_id>")
def game_detail(game_id):
    conn = get_connection()
    cur = get_dict_cursor(conn)

    # OYUN + DEVELOPER
    cur.execute(
        """
        SELECT
            g.game_id,
            g.name,
            g.release_date,
            g.price,
            g.image_url,
            g.description,
            d.developer_id,
            d.developer_name
        FROM games g
        LEFT JOIN developers d ON g.developer_id = d.developer_id
        WHERE g.game_id = %s
        """,
        (game_id,),
    )
    game = cur.fetchone()

    if not game:
        cur.close()
        conn.close()
        abort(404)

    # TAGLER
    cur.execute(
        """
        SELECT t.tag_id, t.tag_name
        FROM tags t
        JOIN game_tags gt ON t.tag_id = gt.tag_id
        WHERE gt.game_id = %s
        ORDER BY t.tag_name
        """,
        (game_id,),
    )
    tags = cur.fetchall()

    # KATEGORİLER
    cur.execute(
        """
        SELECT c.category_id, c.category_name
        FROM categories c
        JOIN game_categories gc ON c.category_id = gc.category_id
        WHERE gc.game_id = %s
        ORDER BY c.category_name
        """,
        (game_id,),
    )
    categories = cur.fetchall()

    # ACHIEVEMENTS
    cur.execute(
        """
        SELECT achievement_id, achievement_name, description, rarity
        FROM achievements
        WHERE game_id = %s
        ORDER BY rarity ASC, achievement_id
        """,
        (game_id,),
    )
    achievements = cur.fetchall()

    # Kullanıcı giriş yaptıysa, hangi achievements unlock edilmiş?
    unlocked_ids = set()
    user = getattr(g, "current_user", None)
    if user:
        cur.execute(
            """
            SELECT achievement_id
            FROM user_achivements
            WHERE user_id = %s
            """,
            (user["user_id"],),
        )
        rows = cur.fetchall()
        unlocked_ids = {row["achievement_id"] for row in rows}

    for ach in achievements:
        ach["unlocked"] = ach["achievement_id"] in unlocked_ids

    # REVIEWLER
    cur.execute(
        """
        SELECT review_id, game_id, review_text, review_score, review_vote
        FROM reviews
        WHERE game_id = %s
        ORDER BY review_vote DESC, review_id DESC
        LIMIT 50
        """,
        (game_id,),
    )
    reviews = cur.fetchall()

    # Koleksiyon bilgileri
    user_collections = []
    collections_without_game = []
    collections_with_game = []
    collections_with_game_count = 0
    all_collections_have_game = False

    if user:
        cur.execute(
            """
            SELECT
                c.collection_id,
                c.collection_name,
                CASE WHEN cg.game_id IS NULL THEN 0 ELSE 1 END AS has_game
            FROM collections c
            LEFT JOIN collection_games cg
                   ON c.collection_id = cg.collection_id
                  AND cg.game_id = %s
            WHERE c.user_id = %s
            ORDER BY c.created_date DESC, c.collection_id DESC
            """,
            (game_id, user["user_id"]),
        )
        user_collections = cur.fetchall()

        if user_collections:
            collections_without_game = [c for c in user_collections if not c["has_game"]]
            collections_with_game = [c for c in user_collections if c["has_game"]]
            collections_with_game_count = len(collections_with_game)
            all_collections_have_game = len(collections_without_game) == 0

    print(
        f"[DEBUG] game_detail: game_id={game_id}, "
        f"reviews={len(reviews)}, achievements={len(achievements)}, "
        f"user_collections={len(user_collections)}, "
        f"collections_with_game={collections_with_game_count}, "
        f"all_collections_have_game={all_collections_have_game}"
    )

    cur.close()
    conn.close()

    game["tags"] = tags
    game["categories"] = categories
    game["reviews"] = reviews
    game["achievements"] = achievements

    return render_template(
        "game_detail.html",
        game=game,
        tags=tags,
        categories=categories,
        reviews=reviews,
        achievements=achievements,
        user_collections=user_collections,
        collections_without_game=collections_without_game,
        collections_with_game=collections_with_game,
        collections_with_game_count=collections_with_game_count,
        all_collections_have_game=all_collections_have_game,
    )


@app.route("/category/<int:category_id>")
def category_detail(category_id):
  
    conn = get_connection()
    cur = get_dict_cursor(conn)

    cur.execute(
        "SELECT category_name FROM categories WHERE category_id = %s",
        (category_id,),
    )
    row = cur.fetchone()
    if not row:
        cur.close()
        conn.close()
        abort(404)

    title = row["category_name"]

    cur.execute(
        """
        SELECT g.game_id, g.name, g.release_date, g.price
        FROM games g
        JOIN game_categories gc ON g.game_id = gc.game_id
        WHERE gc.category_id = %s
        ORDER BY g.release_date DESC, g.game_id
        """,
        (category_id,),
    )
    games = cur.fetchall()

    cur.close()
    conn.close()

    return render_template("category_detail.html", title=title, games=games)


@app.route("/tag/<int:tag_id>")
def tag_detail(tag_id):
    conn = get_connection()
    cur = get_dict_cursor(conn)

    cur.execute(
        "SELECT tag_name FROM tags WHERE tag_id = %s",
        (tag_id,),
    )
    row = cur.fetchone()
    if not row:
        cur.close()
        conn.close()
        abort(404)

    tag_name = row["tag_name"]
    title = f"Tag: {tag_name}"

    cur.execute(
        """
        SELECT g.game_id, g.name, g.release_date, g.price
        FROM games g
        JOIN game_tags gt ON g.game_id = gt.game_id
        WHERE gt.tag_id = %s
        ORDER BY g.release_date DESC, g.game_id
        """,
        (tag_id,),
    )
    games = cur.fetchall()

    cur.close()
    conn.close()

    return render_template("category_detail.html", title=title, games=games)


@app.route("/developer/<int:developer_id>")
def developer_detail(developer_id):
   
    conn = get_connection()
    cur = get_dict_cursor(conn)

    # Developer bilgisi
    cur.execute(
        """
        SELECT developer_id, developer_name, products, rating
        FROM developers
        WHERE developer_id = %s
        """,
        (developer_id,),
    )
    developer = cur.fetchone()
    if not developer:
        cur.close()
        conn.close()
        abort(404)

    # Bu developer'ın oyunları
    cur.execute(
        """
        SELECT game_id, name, release_date, price
        FROM games
        WHERE developer_id = %s
        ORDER BY release_date DESC, game_id
        """,
        (developer_id,),
    )
    games = cur.fetchall()

    cur.close()
    conn.close()

    return render_template(
        "developer_detail.html",
        developer=developer,
        games=games,
    )


# -----------------------
# DEVELOPER ADMIN (CRUD)
# -----------------------


@app.route("/admin/developers")
@admin_required
def admin_developer_list():
   
    page = request.args.get("page", 1, type=int)
    per_page = 50
    offset = (page - 1) * per_page

    q = request.args.get("q", "").strip()

    conn = get_connection()
    cur = get_dict_cursor(conn)

    if q:
        pattern = f"%{q}%"
        # Toplam kaç developer var? (filtreli)
        cur.execute(
            "SELECT COUNT(*) AS cnt FROM developers WHERE developer_name LIKE %s",
            (pattern,),
        )
        row = cur.fetchone()
        total = row["cnt"] if row else 0

        cur.execute(
            """
            SELECT
                d.developer_id,
                d.developer_name,
                d.products,
                d.rating,
                COUNT(g.game_id) AS game_count
            FROM developers d
            LEFT JOIN games g ON d.developer_id = g.developer_id
            WHERE d.developer_name LIKE %s
            GROUP BY d.developer_id, d.developer_name, d.products, d.rating
            ORDER BY d.products DESC, d.developer_name
            LIMIT %s OFFSET %s
            """,
            (pattern, per_page, offset),
        )
    else:
        cur.execute("SELECT COUNT(*) AS cnt FROM developers")
        row = cur.fetchone()
        total = row["cnt"] if row else 0

        cur.execute(
            """
            SELECT
                d.developer_id,
                d.developer_name,
                d.products,
                d.rating,
                COUNT(g.game_id) AS game_count
            FROM developers d
            LEFT JOIN games g ON d.developer_id = g.developer_id
            GROUP BY d.developer_id, d.developer_name, d.products, d.rating
            ORDER BY d.products DESC, d.developer_name
            LIMIT %s OFFSET %s
            """,
            (per_page, offset),
        )

    items = cur.fetchall()

    cur.close()
    conn.close()

    devs = Pagination(items, page, per_page, total)

    return render_template("admin_developer_list.html", devs=devs, q=q)


@app.route("/admin/developers/new", methods=["GET", "POST"])
@admin_required
def admin_developer_create():
   
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        products_raw = request.form.get("products", "").strip()
        rating_raw = request.form.get("rating", "").strip()

        if not name:
            flash("Developer name is required.", "danger")
            return redirect(url_for("admin_developer_create"))

        # products parse
        products = 0
        if products_raw:
            try:
                products = int(products_raw)
            except ValueError:
                products = 0

        # rating parse
        rating = None
        if rating_raw:
            try:
                rating = float(rating_raw)
            except ValueError:
                rating = None

        conn = get_connection()
        cur = conn.cursor()
        try:
            cur.execute(
                """
                INSERT INTO developers (developer_name, products, rating)
                VALUES (%s, %s, %s)
                """,
                (name, products, rating),
            )
            conn.commit()
            flash("Developer created.", "success")
        except mysql.connector.IntegrityError:
            conn.rollback()
            flash("A developer with this name already exists.", "danger")
            cur.close()
            conn.close()
            return redirect(url_for("admin_developer_create"))

        cur.close()
        conn.close()
        return redirect(url_for("admin_developer_list"))

    return render_template("admin_developer_edit.html", developer=None, mode="create")


@app.route("/admin/developers/<int:developer_id>/edit", methods=["GET", "POST"])
@admin_required
def admin_developer_update(developer_id):
    
    conn = get_connection()
    cur = get_dict_cursor(conn)
    cur.execute(
        """
        SELECT developer_id, developer_name, products, rating
        FROM developers
        WHERE developer_id = %s
        """,
        (developer_id,),
    )
    developer = cur.fetchone()
    if not developer:
        cur.close()
        conn.close()
        abort(404)

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        products_raw = request.form.get("products", "").strip()
        rating_raw = request.form.get("rating", "").strip()

        if not name:
            flash("Developer name is required.", "danger")
            cur.close()
            conn.close()
            return redirect(
                url_for("admin_developer_update", developer_id=developer_id)
            )

        # products parse
        products = 0
        if products_raw:
            try:
                products = int(products_raw)
            except ValueError:
                products = 0

        # rating parse
        rating = None
        if rating_raw:
            try:
                rating = float(rating_raw)
            except ValueError:
                rating = None

        cur2 = conn.cursor()
        try:
            cur2.execute(
                """
                UPDATE developers
                SET developer_name = %s,
                    products = %s,
                    rating = %s
                WHERE developer_id = %s
                """,
                (name, products, rating, developer_id),
            )
            conn.commit()
            flash("Developer updated.", "success")
        except mysql.connector.IntegrityError:
            conn.rollback()
            flash("Another developer with this name already exists.", "danger")
            cur2.close()
            cur.close()
            conn.close()
            return redirect(
                url_for("admin_developer_update", developer_id=developer_id)
            )

        cur2.close()
        cur.close()
        conn.close()
        return redirect(url_for("admin_developer_list"))

    cur.close()
    conn.close()
    return render_template("admin_developer_edit.html", developer=developer, mode="edit")


@app.route("/admin/developers/<int:developer_id>/delete")
@admin_required
def admin_developer_delete(developer_id):
   
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "DELETE FROM developers WHERE developer_id = %s",
        (developer_id,),
    )
    conn.commit()
    cur.close()
    conn.close()

    flash("Developer deleted.", "info")
    return redirect(url_for("admin_developer_list"))


# -----------------------
# CATEGORY CRUD (ADMIN)
# -----------------------


@app.route("/categories")
@admin_required
def category_list():
   
    conn = get_connection()
    cur = get_dict_cursor(conn)
    cur.execute(
        """
        SELECT category_id, category_name, description, number_of_games
        FROM categories
        ORDER BY category_name
        """
    )
    categories = cur.fetchall()
    cur.close()
    conn.close()
    return render_template("category_list.html", categories=categories)


@app.route("/categories/new", methods=["GET", "POST"])
@admin_required
def category_create():
   
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        description = request.form.get("description")

        if not name:
            return redirect(url_for("category_create"))

        conn = get_connection()
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO categories (category_name, description)
            VALUES (%s, %s)
            """,
            (name, description),
        )
        conn.commit()
        cur.close()
        conn.close()

        return redirect(url_for("category_list"))

    return render_template("category_create.html")


@app.route("/categories/<int:category_id>")
@admin_required
def category_read(category_id):
   
    conn = get_connection()
    cur = get_dict_cursor(conn)

    # kategori satırı
    cur.execute(
        """
        SELECT category_id, category_name, description, number_of_games
        FROM categories
        WHERE category_id = %s
        """,
        (category_id,),
    )
    category = cur.fetchone()
    if not category:
        cur.close()
        conn.close()
        abort(404)

    # bu kategoriye bağlı oyunlar
    cur.execute(
        """
        SELECT g.game_id, g.name, g.release_date, g.price
        FROM games g
        JOIN game_categories gc ON g.game_id = gc.game_id
        WHERE gc.category_id = %s
        ORDER BY g.release_date DESC, g.game_id
        """,
        (category_id,),
    )
    games = cur.fetchall()

    cur.close()
    conn.close()

    title = category["category_name"]
    return render_template(
        "category_detail.html", title=title, category=category, games=games
    )


@app.route("/categories/<int:category_id>/edit", methods=["GET", "POST"])
@admin_required
def category_update(category_id):
   
    conn = get_connection()
    cur = get_dict_cursor(conn)

    cur.execute(
        """
        SELECT category_id, category_name, description
        FROM categories
        WHERE category_id = %s
        """,
        (category_id,),
    )
    category = cur.fetchone()
    if not category:
        cur.close()
        conn.close()
        abort(404)

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        description = request.form.get("description")

        if not name:
            cur.close()
            conn.close()
            return redirect(url_for("category_update", category_id=category_id))

        cur2 = conn.cursor()
        cur2.execute(
            """
            UPDATE categories
            SET category_name = %s, description = %s
            WHERE category_id = %s
            """,
            (name, description, category_id),
        )
        conn.commit()
        cur2.close()
        cur.close()
        conn.close()

        return redirect(url_for("category_read", category_id=category_id))

    cur.close()
    conn.close()
    return render_template("category_edit.html", category=category)


@app.route("/categories/<int:category_id>/delete")
@admin_required
def category_delete(category_id):
   
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "DELETE FROM categories WHERE category_id = %s",
        (category_id,),
    )
    conn.commit()
    cur.close()
    conn.close()
    return redirect(url_for("category_list"))


@app.route("/categories/search")
@admin_required
def category_search():
    
    q = request.args.get("q", "").strip()
    pattern = f"%{q}%"

    conn = get_connection()
    cur = get_dict_cursor(conn)
    cur.execute(
        """
        SELECT category_id, category_name, description, number_of_games
        FROM categories
        WHERE category_name LIKE %s
        ORDER BY category_name
        """,
        (pattern,),
    )
    categories = cur.fetchall()
    cur.close()
    conn.close()

    return render_template("category_search.html", categories=categories, q=q)


# -----------------------
# TAG CRUD (ADMIN)
# -----------------------


@app.route("/tags")
@admin_required
def tag_list():
   
    conn = get_connection()
    cur = get_dict_cursor(conn)
    cur.execute(
        """
        SELECT tag_id, tag_name, description, number_of_games
        FROM tags
        ORDER BY number_of_games DESC, tag_name
        """
    )
    tags = cur.fetchall()
    cur.close()
    conn.close()
    return render_template("tag_list.html", tags=tags)


@app.route("/tags/new", methods=["GET", "POST"])
@admin_required
def tag_create():
    
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        description = request.form.get("description")

        if not name:
            flash("Tag adı zorunludur.", "danger")
            return redirect(url_for("tag_create"))

        conn = get_connection()
        cur = conn.cursor()
        try:
            cur.execute(
                """
                INSERT INTO tags (tag_name, description)
                VALUES (%s, %s)
                """,
                (name, description),
            )
            conn.commit()
        except mysql.connector.IntegrityError:
            conn.rollback()
            cur.close()
            conn.close()
            flash("Bu tag adı zaten kullanılıyor.", "danger")
            return redirect(url_for("tag_create"))

        cur.close()
        conn.close()
        flash("Tag oluşturuldu.", "success")
        return redirect(url_for("tag_list"))

    return render_template("tag_create.html")


@app.route("/tags/<int:tag_id>/edit", methods=["GET", "POST"])
@admin_required
def tag_update(tag_id):
    
    conn = get_connection()
    cur = get_dict_cursor(conn)

    cur.execute(
        """
        SELECT tag_id, tag_name, description, number_of_games
        FROM tags
        WHERE tag_id = %s
        """,
        (tag_id,),
    )
    tag = cur.fetchone()
    if not tag:
        cur.close()
        conn.close()
        abort(404)

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        description = request.form.get("description")

        if not name:
            flash("Tag adı boş olamaz.", "danger")
            cur.close()
            conn.close()
            return redirect(url_for("tag_update", tag_id=tag_id))

        cur2 = conn.cursor()
        try:
            cur2.execute(
                """
                UPDATE tags
                SET tag_name = %s, description = %s
                WHERE tag_id = %s
                """,
                (name, description, tag_id),
            )
            conn.commit()
        except mysql.connector.IntegrityError:
            conn.rollback()
            cur2.close()
            cur.close()
            conn.close()
            flash("Bu tag adı zaten kullanılıyor.", "danger")
            return redirect(url_for("tag_update", tag_id=tag_id))

        cur2.close()
        cur.close()
        conn.close()
        flash("Tag güncellendi.", "success")
        return redirect(url_for("tag_list"))

    cur.close()
    conn.close()
    return render_template("tag_edit.html", tag=tag)


@app.route("/tags/<int:tag_id>/delete")
@admin_required
def tag_delete(tag_id):
   
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "DELETE FROM tags WHERE tag_id = %s",
        (tag_id,),
    )
    conn.commit()
    cur.close()
    conn.close()
    flash("Tag silindi.", "info")
    return redirect(url_for("tag_list"))


@app.route("/tags/search")
@admin_required
def tag_search():
   
    q = request.args.get("q", "").strip()
    pattern = f"%{q}%"

    conn = get_connection()
    cur = get_dict_cursor(conn)
    cur.execute(
        """
        SELECT tag_id, tag_name, description, number_of_games
        FROM tags
        WHERE tag_name LIKE %s
        ORDER BY number_of_games DESC, tag_name
        """,
        (pattern,),
    )
    tags = cur.fetchall()
    cur.close()
    conn.close()

    return render_template("tag_search.html", tags=tags, q=q)


# -----------------------
# GAME - CATEGORY RELATION (GAME_CATEGORIES)
# -----------------------


@app.route("/games/<int:game_id>/categories/add", methods=["POST"])
@admin_required
def add_category_to_game(game_id):
   
    category_id = request.form.get("category_id")
    if not category_id:
        return redirect(url_for("game_detail", game_id=game_id))

    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT IGNORE INTO game_categories (game_id, category_id, is_primary)
        VALUES (%s, %s, 0)
        """,
        (game_id, category_id),
    )
    conn.commit()
    cur.close()
    conn.close()

    return redirect(url_for("game_detail", game_id=game_id))


@app.route("/games/<int:game_id>/categories/<int:category_id>/remove")
@admin_required
def remove_category_from_game(game_id, category_id):
    
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        DELETE FROM game_categories
        WHERE game_id = %s AND category_id = %s
        """,
        (game_id, category_id),
    )
    conn.commit()
    cur.close()
    conn.close()

    return redirect(url_for("game_detail", game_id=game_id))


@app.route("/signup", methods=["GET", "POST"])
def signup():
  
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        country = request.form.get("country", "").strip()

        if not username or not email or not password:
            flash("Username, email ve şifre zorunlu.", "danger")
            return redirect(url_for("signup"))

        password_hash = generate_password_hash(password)

        conn = get_connection()
        cur = conn.cursor()

        try:
            cur.execute(
                """
                INSERT INTO users (username, email, password_hash, country)
                VALUES (%s, %s, %s, %s)
                """,
                (username, email, password_hash, country),
            )
            conn.commit()
        except mysql.connector.IntegrityError:
            # username veya email unique constraint
            conn.rollback()
            cur.close()
            conn.close()
            flash("Bu username veya email zaten kullanılıyor.", "danger")
            return redirect(url_for("signup"))

        user_id = cur.lastrowid
        cur.close()
        conn.close()

        session["user_id"] = user_id
        flash("Welcome to Nebula!", "success")
        return redirect(url_for("home"))

    return render_template("signup.html")


@app.route("/login", methods=["GET", "POST"])
def login():
   
    if request.method == "POST":
        identity = request.form.get("identity", "").strip()  # username veya email
        password = request.form.get("password", "")

        if not identity or not password:
            flash("Lütfen kullanıcı adı/email ve şifre gir.", "danger")
            return redirect(url_for("login"))

        conn = get_connection()
        cur = get_dict_cursor(conn)
        cur.execute(
            """
            SELECT user_id, username, email, password_hash
            FROM users
            WHERE username = %s OR email = %s
            """,
            (identity, identity),
        )
        user = cur.fetchone()
        cur.close()
        conn.close()

        if not user or not check_password_hash(user["password_hash"], password):
            flash("Geçersiz giriş bilgileri.", "danger")
            return redirect(url_for("login"))

        session["user_id"] = user["user_id"]
        flash(f"Hoş geldin, {user['username']}!", "success")
        return redirect(url_for("home"))

    return render_template("login.html")


@app.route("/logout")
def logout():
   
    session.pop("user_id", None)
    flash("Çıkış yapıldı.", "info")
    return redirect(url_for("home"))


# -----------------------
# ACHIEVEMENTS (USER UNLOCK)
# -----------------------


@app.route("/game/<int:game_id>/achievements/<int:achievement_id>/unlock", methods=["POST"])
@login_required
def unlock_achievement(game_id, achievement_id):
   
    user = g.current_user
    user_id = user["user_id"]

    conn = get_connection()
    cur = conn.cursor()

    # Achievement gerçekten bu oyuna mı ait, kontrol edelim
    cur.execute(
        """
        SELECT COUNT(*)
        FROM achievements
        WHERE achievement_id = %s AND game_id = %s
        """,
        (achievement_id, game_id),
    )
    row = cur.fetchone()
    exists = row[0] if row else 0
    if not exists:
        cur.close()
        conn.close()
        abort(404)

    # Kullanıcı-achievement eşleşmesini ekle (varsa IGNORE)
    cur.execute(
        """
        INSERT IGNORE INTO user_achivements (user_id, achievement_id)
        VALUES (%s, %s)
        """,
        (user_id, achievement_id),
    )
    conn.commit()
    cur.close()
    conn.close()

    flash("Achievement unlocked!", "success")
    return redirect(url_for("game_detail", game_id=game_id))



# -----------------------
# REVIEW CRUD
# -----------------------



@app.route("/game/<int:game_id>/reviews/new", methods=["POST"])
def review_create(game_id):

    text = request.form.get("text", "").strip()
    score_raw = request.form.get("score")
    vote_raw = request.form.get("vote")

    if not text:
        return redirect(url_for("game_detail", game_id=game_id))

    # score parse
    score = None
    if score_raw not in (None, ""):
        try:
            score = int(score_raw)
        except ValueError:
            score = None

    # vote parse
    vote = 0
    if vote_raw not in (None, ""):
        try:
            vote = int(vote_raw)
        except ValueError:
            vote = 0

    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO reviews (game_id, review_text, review_score, review_vote)
        VALUES (%s, %s, %s, %s)
        """,
        (game_id, text, score, vote),
    )
    conn.commit()
    cur.close()
    conn.close()

    return redirect(url_for("game_detail", game_id=game_id))

@app.route("/reviews/create", methods=["GET", "POST"])
@admin_required
def admin_review_create():
    conn = get_connection()
    cur = get_dict_cursor(conn)

    # Form için tüm oyunları al (dropdown için)
    cur.execute("""
        SELECT game_id, name
        FROM games LIMIT 200
    """)
    games = cur.fetchall()

    if request.method == "POST":
        game_id = request.form.get("game_id")
        text = request.form.get("text", "").strip()
        score_raw = request.form.get("score")
        vote_raw = request.form.get("vote")

        # Validation
        if not game_id or not text:
            flash("Game and review text are required.", "danger")
            return render_template("admin_review_create.html", games=games)

        # Score parse
        score = None
        if score_raw not in ("", None):
            try:
                score = int(score_raw)
            except ValueError:
                flash("Score must be a number.", "danger")
                return render_template("admin_review_create.html", games=games)

        # Vote parse
        vote = 0
        if vote_raw not in ("", None):
            try:
                vote = int(vote_raw)
            except ValueError:
                flash("Vote must be a number.", "danger")
                return render_template("admin_review_create.html", games=games)

        # Insert query
        cur2 = conn.cursor()
        cur2.execute("""
            INSERT INTO reviews (game_id, review_text, review_score, review_vote)
            VALUES (%s, %s, %s, %s)
        """, (game_id, text, score, vote))

        conn.commit()
        cur2.close()
        cur.close()
        conn.close()

        flash("Review created successfully!", "success")
        return redirect(url_for("admin_review_search"))

    cur.close()
    conn.close()
    return render_template("admin_review_create.html", games=games)



@app.route("/reviews/<int:review_id>")
def review_read(review_id):

    conn = get_connection()
    cur = get_dict_cursor(conn)
    cur.execute(
        """
        SELECT review_id, game_id, review_text, review_score, review_vote
        FROM reviews
        WHERE review_id = %s
        """,
        (review_id,),
    )
    review = cur.fetchone()
    if not review:
        cur.close()
        conn.close()
        abort(404)

    cur.execute(
        """
        SELECT game_id, name
        FROM games
        WHERE game_id = %s
        """,
        (review["game_id"],),
    )
    game = cur.fetchone()

    cur.close()
    conn.close()

    return render_template("review_detail.html", review=review, game=game)


@app.route("/reviews/<int:review_id>/edit", methods=["GET", "POST"])
@admin_required
def review_update(review_id):

    conn = get_connection()
    cur = get_dict_cursor(conn)
    cur.execute(
        """
        SELECT review_id, game_id, review_text, review_score, review_vote
        FROM reviews
        WHERE review_id = %s
        """,
        (review_id,),
    )
    review = cur.fetchone()
    if not review:
        cur.close()
        conn.close()
        abort(404)

    if request.method == "POST":
        text = request.form.get("text", "").strip()
        score_raw = request.form.get("score")
        vote_raw = request.form.get("vote")

        if not text:
            cur.close()
            conn.close()
            return redirect(url_for("review_update", review_id=review_id))

        score = None
        if score_raw not in (None, ""):
            try:
                score = int(score_raw)
            except ValueError:
                score = None

        vote = 0
        if vote_raw not in (None, ""):
            try:
                vote = int(vote_raw)
            except ValueError:
                vote = 0

        cur2 = conn.cursor()
        cur2.execute(
            """
            UPDATE reviews
            SET review_text = %s,
                review_score = %s,
                review_vote = %s
            WHERE review_id = %s
            """,
            (text, score, vote, review_id),
        )
        conn.commit()
        cur2.close()
        cur.close()
        conn.close()

        return redirect(url_for("review_read", review_id=review_id))

    cur.close()
    conn.close()
    return render_template("review_edit.html", review=review)


@app.route("/reviews/<int:review_id>/delete")
@admin_required
def review_delete(review_id):

    conn = get_connection()
    cur = get_dict_cursor(conn)
    cur.execute(
        """
        SELECT game_id
        FROM reviews
        WHERE review_id = %s
        """,
        (review_id,),
    )
    row = cur.fetchone()
    if not row:
        cur.close()
        conn.close()
        abort(404)

    game_id = row["game_id"]

    cur2 = conn.cursor()
    cur2.execute(
        "DELETE FROM reviews WHERE review_id = %s",
        (review_id,),
    )
    conn.commit()
    cur2.close()
    cur.close()
    conn.close()

    return redirect(request.referrer or url_for("admin_review_search"))


@app.route("/reviews/search")
def review_search():

    q = request.args.get("q", "").strip()
    pattern = f"%{q}%"

    conn = get_connection()
    cur = get_dict_cursor(conn)
    cur.execute(
        """
        SELECT review_id, game_id, review_text, review_score, review_vote
        FROM reviews
        WHERE review_text LIKE %s
        ORDER BY review_id DESC
        """,
        (pattern,),
    )
    reviews = cur.fetchall()
    cur.close()
    conn.close()

    return render_template("review_search.html", reviews=reviews, q=q)


@app.route("/admin/reviews")
@admin_required
def admin_review_search():
    page = request.args.get("page", 1, type=int)
    per_page = 20
    offset = (page - 1) * per_page

    filters = []
    params = []

    # Filters
    game_id = request.args.get("game_id", "").strip()
    review_score = request.args.get("score", "").strip()
    review_vote = request.args.get("vote", "").strip()
    review_id = request.args.get("review_id", "").strip()
    review_text = request.args.get("text", "").strip()

    if review_id:
        filters.append("r.review_id = %s")
        params.append(review_id)

    if game_id:
        filters.append("r.game_id = %s")
        params.append(game_id)

    if review_score:
        filters.append("r.review_score = %s")
        params.append(review_score)

    if review_vote:
        filters.append("r.review_vote = %s")
        params.append(review_vote)

    if review_text:
        filters.append("r.review_text LIKE %s")
        params.append(f"%{review_text}%")

    where_clause = " AND ".join(filters)
    if where_clause:
        where_clause = "WHERE " + where_clause

    conn = get_connection()
    cur = get_dict_cursor(conn)

    # total count
    cur.execute(f"SELECT COUNT(*) AS cnt FROM reviews r {where_clause}", params)
    total = cur.fetchone()["cnt"]

    # fetch page
    cur.execute(f"""
        SELECT r.review_id, r.game_id, g.name AS game_name,
               r.review_text, r.review_score, r.review_vote
        FROM reviews r
        LEFT JOIN games g ON r.game_id = g.game_id
        {where_clause}
        ORDER BY r.review_id DESC
        LIMIT %s OFFSET %s
    """, params + [per_page, offset])

    reviews = cur.fetchall()

    cur.execute("SELECT game_id, name FROM games LIMIT 200")
    game_list = cur.fetchall()

    cur.close()
    conn.close()

    pagination = Pagination(reviews, page, per_page, total)

    return render_template(
        "admin_review_home.html",
        reviews=reviews,
        pagination=pagination,
        game_list=game_list
    )

@app.route("/filters")
def filters():

    # ---------------- Pagination ----------------
    page = request.args.get("page", 1, type=int)
    per_page = 10
    offset = (page - 1) * per_page

    # ---------------- Filters ----------------
    game_name = request.args.get("game") or None
    developer = request.args.get("developer") or None
    max_price = request.args.get("max_price") or None
    min_score = request.args.get("min_score") or None
    keyword = request.args.get("keyword") or None

    category_ids = [c for c in request.args.getlist("category_ids") if c]
    tag_ids = [t for t in request.args.getlist("tag_ids") if t]

    conn = get_connection()
    cur = get_dict_cursor(conn)

    # =====================================================
    # AND SQL (CATEGORY & TAG)
    # =====================================================
    category_and_sql = ""
    tag_and_sql = ""
    params = []

    if category_ids:
        category_and_sql = f"""
        AND g.game_id IN (
            SELECT gc.game_id
            FROM game_categories gc
            WHERE gc.category_id IN ({",".join(["%s"] * len(category_ids))})
            GROUP BY gc.game_id
            HAVING COUNT(DISTINCT gc.category_id) = {len(category_ids)}
        )
        """
        params.extend(category_ids)

    if tag_ids:
        tag_and_sql = f"""
        AND g.game_id IN (
            SELECT gt.game_id
            FROM game_tags gt
            WHERE gt.tag_id IN ({",".join(["%s"] * len(tag_ids))})
            GROUP BY gt.game_id
            HAVING COUNT(DISTINCT gt.tag_id) = {len(tag_ids)}
        )
        """
        params.extend(tag_ids)

    # =====================================================
    # GAME_ID LIST
    # =====================================================
    cur.execute(f"""
        SELECT DISTINCT g.game_id
        FROM games g
        LEFT JOIN developers d ON g.developer_id = d.developer_id
        LEFT JOIN reviews r ON g.game_id = r.game_id

        WHERE (%s IS NULL OR g.name LIKE %s)
          AND (%s IS NULL OR d.developer_name LIKE %s)
          AND (%s IS NULL OR g.price <= %s)
          AND (
                %s IS NULL OR g.game_id IN (
                    SELECT r2.game_id
                    FROM reviews r2
                    WHERE r2.review_text LIKE %s
                )
          )
          {category_and_sql}
          {tag_and_sql}

        GROUP BY g.game_id
        HAVING (%s IS NULL OR AVG(r.review_score) >= %s)

        ORDER BY g.game_id
        LIMIT %s OFFSET %s
    """, (
        game_name, f"%{game_name}%" if game_name else None,
        developer, f"%{developer}%" if developer else None,
        max_price, max_price,
        keyword, f"%{keyword}%" if keyword else None,
        *params,
        min_score, min_score,
        per_page, offset
    ))

    game_ids = [row["game_id"] for row in cur.fetchall()]

    # -----------------------------------------------------
    # TOTAL COUNT SAYI
    # -----------------------------------------------------
    cur.execute(f"""
        SELECT COUNT(*) AS cnt FROM (
            SELECT g.game_id
            FROM games g
            LEFT JOIN developers d ON g.developer_id = d.developer_id
            LEFT JOIN reviews r ON g.game_id = r.game_id

            WHERE (%s IS NULL OR g.name LIKE %s)
              AND (%s IS NULL OR d.developer_name LIKE %s)
              AND (%s IS NULL OR g.price <= %s)
              AND (
                    %s IS NULL OR g.game_id IN (
                        SELECT r2.game_id
                        FROM reviews r2
                        WHERE r2.review_text LIKE %s
                    )
              )
              {category_and_sql}
              {tag_and_sql}

            GROUP BY g.game_id
            HAVING (%s IS NULL OR AVG(r.review_score) >= %s)
        ) x
    """, (
        game_name, f"%{game_name}%" if game_name else None,
      








# -----------------------
# COLLECTIONS (USER)
# -----------------------

@app.route("/collections")
def collections_root():

    return redirect(url_for("collections_public"))


@app.route("/collections/overview")
def collections_overview():

    return redirect(url_for("collections_public"))


@app.route("/collections/public")
def collections_public():

    conn = get_connection()
    cur = get_dict_cursor(conn)

    cur.execute(
        """
        SELECT c.collection_id,
               c.collection_name,
               c.created_date,
               c.visibility,
               c.user_id,
               u.username,
               COUNT(cg.game_id) AS game_count
        FROM collections c
        LEFT JOIN users u ON c.user_id = u.user_id
        LEFT JOIN collection_games cg ON c.collection_id = cg.collection_id
        WHERE c.visibility = 1
        GROUP BY c.collection_id, c.collection_name, c.created_date,
                 c.visibility, c.user_id, u.username
        ORDER BY c.created_date DESC, c.collection_id DESC
        """
    )
    collections = cur.fetchall()

    cur.close()
    conn.close()

    return render_template(
        "collections_list.html",
        collections=collections,
        mode="public",
    )


@app.route("/my/collections")
@app.route("/collections/mine")
@login_required
def collections_mine():

    user = g.current_user
    user_id = user["user_id"]

    conn = get_connection()
    cur = get_dict_cursor(conn)
    cur.execute(
        """
        SELECT c.collection_id,
               c.collection_name,
               c.created_date,
               c.visibility,
               COUNT(cg.game_id) AS game_count
        FROM collections c
        LEFT JOIN collection_games cg
               ON c.collection_id = cg.collection_id
        WHERE c.user_id = %s
        GROUP BY c.collection_id, c.collection_name, c.created_date, c.visibility
        ORDER BY c.created_date DESC, c.collection_id DESC
        """,
        (user_id,),
    )
    collections = cur.fetchall()
    cur.close()
    conn.close()

    return render_template(
        "collections_list.html",
        collections=collections,
        mode="mine",
    )


@app.route("/collections/new", methods=["GET", "POST"])
@login_required
def collection_create_user():

    user = g.current_user
    user_id = user["user_id"]

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        visibility_flag = request.form.get("visibility") == "on"

        if not name:
            flash("Collection name cannot be empty.", "danger")
            return redirect(url_for("collection_create_user"))

        conn = get_connection()
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO collections (user_id, collection_name, visibility)
            VALUES (%s, %s, %s)
            """,
            (user_id, name, visibility_flag),
        )
        conn.commit()
        collection_id = cur.lastrowid
        cur.close()
        conn.close()

        flash("Collection created.", "success")
        return redirect(url_for("collection_detail", collection_id=collection_id))

    return render_template("collection_create.html")


@app.route("/collections/<int:collection_id>")
def collection_detail(collection_id):

    conn = get_connection()
    cur = get_dict_cursor(conn)
    cur.execute(
        """
        SELECT c.collection_id,
               c.collection_name,
               c.created_date,
               c.visibility,
               c.user_id,
               u.username
        FROM collections c
        LEFT JOIN users u ON c.user_id = u.user_id
        WHERE c.collection_id = %s
        """,
        (collection_id,),
    )
    collection = cur.fetchone()
    if not collection:
        cur.close()
        conn.close()
        abort(404)

    user = getattr(g, "current_user", None)
    is_owner = bool(user and user["user_id"] == collection["user_id"])
    is_admin_user = bool(user and user.get("is_admin"))

    # Private koleksiyon -> sadece sahibi veya admin görebilir
    if not collection["visibility"] and not (is_owner or is_admin_user):
        cur.close()
        conn.close()
        abort(404)

    cur.execute(
        """
        SELECT g.game_id, g.name, g.release_date, g.price
        FROM collection_games cg
        JOIN games g ON cg.game_id = g.game_id
        WHERE cg.collection_id = %s
        ORDER BY g.name, g.game_id
        """,
        (collection_id,),
    )
    games = cur.fetchall()

    cur.close()
    conn.close()

    return render_template(
        "collection_detail.html",
        collection=collection,
        games=games,
        is_owner=is_owner,
    )


@app.route("/collections/<int:collection_id>/edit", methods=["GET", "POST"])
@login_required
def collection_edit(collection_id):

    user = g.current_user

    conn = get_connection()
    cur = get_dict_cursor(conn)
    cur.execute(
        """
        SELECT collection_id, user_id, collection_name, visibility
        FROM collections
        WHERE collection_id = %s
        """,
        (collection_id,),
    )
    collection = cur.fetchone()
    if not collection:
        cur.close()
        conn.close()
        abort(404)

    is_owner = user["user_id"] == collection["user_id"]
    is_admin_user = user.get("is_admin")

    if not (is_owner or is_admin_user):
        cur.close()
        conn.close()
        flash("Bu koleksiyonu düzenleme yetkin yok.", "danger")
        return redirect(url_for("home"))

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        visibility_flag = request.form.get("visibility") == "on"

        if not name:
            flash("Collection name cannot be empty.", "danger")
            cur.close()
            conn.close()
            return redirect(url_for("collection_edit", collection_id=collection_id))

        cur2 = conn.cursor()
        cur2.execute(
            """
            UPDATE collections
            SET collection_name = %s,
                visibility = %s
            WHERE collection_id = %s
            """,
            (name, visibility_flag, collection_id),
        )
        conn.commit()
        cur2.close()
        cur.close()
        conn.close()

        flash("Collection updated.", "success")
        return redirect(url_for("collection_detail", collection_id=collection_id))

    cur.close()
    conn.close()
    return render_template("collection_edit.html", collection=collection)


@app.route("/collections/<int:collection_id>/delete")
@login_required
def collection_delete(collection_id):

    user = g.current_user

    conn = get_connection()
    cur = get_dict_cursor(conn)
    cur.execute(
        """
        SELECT collection_id, user_id
        FROM collections
        WHERE collection_id = %s
        """,
        (collection_id,),
    )
    collection = cur.fetchone()
    if not collection:
        cur.close()
        conn.close()
        abort(404)

    is_owner = user["user_id"] == collection["user_id"]
    is_admin_user = user.get("is_admin")

    if not (is_owner or is_admin_user):
        cur.close()
        conn.close()
        flash("Bu koleksiyonu silme yetkin yok.", "danger")
        return redirect(url_for("home"))

    cur2 = conn.cursor()
    cur2.execute(
        "DELETE FROM collections WHERE collection_id = %s",
        (collection_id,),
    )
    conn.commit()
    cur2.close()
    cur.close()
    conn.close()

    flash("Collection deleted.", "info")
    return redirect(url_for("collections_mine"))


@app.route("/collections/<int:collection_id>/games/add", methods=["POST"])
@login_required
def collection_add_game(collection_id):

    user = g.current_user
    game_id_raw = request.form.get("game_id", "").strip()

    if not game_id_raw:
        flash("Game ID gerekli.", "danger")
        return redirect(url_for("collection_detail", collection_id=collection_id))

    try:
        game_id = int(game_id_raw)
    except ValueError:
        flash("Game ID sayısal olmalı.", "danger")
        return redirect(url_for("collection_detail", collection_id=collection_id))

    conn = get_connection()
    cur = get_dict_cursor(conn)

    cur.execute(
        "SELECT user_id FROM collections WHERE collection_id = %s",
        (collection_id,),
    )
    col = cur.fetchone()
    if not col:
        cur.close()
        conn.close()
        abort(404)

    is_owner = user["user_id"] == col["user_id"]
    is_admin_user = user.get("is_admin")

    if not (is_owner or is_admin_user):
        cur.close()
        conn.close()
        flash("Bu koleksiyona oyun ekleme yetkin yok.", "danger")
        return redirect(url_for("home"))

    cur.execute(
        "SELECT COUNT(*) AS cnt FROM games WHERE game_id = %s",
        (game_id,),
    )
    row = cur.fetchone()
    if not row or row["cnt"] == 0:
        cur.close()
        conn.close()
        flash("Böyle bir oyun bulunamadı.", "danger")
        return redirect(url_for("collection_detail", collection_id=collection_id))

    cur2 = conn.cursor()
    cur2.execute(
        """
        INSERT IGNORE INTO collection_games (collection_id, game_id)
        VALUES (%s, %s)
        """,
        (collection_id, game_id),
    )
    conn.commit()
    cur2.close()
    cur.close()
    conn.close()

    flash("Oyun koleksiyona eklendi.", "success")
    return redirect(url_for("collection_detail", collection_id=collection_id))


@app.route("/collections/<int:collection_id>/games/<int:game_id>/remove", methods=["POST"])
@login_required
def collection_remove_game(collection_id, game_id):

    user = g.current_user

    conn = get_connection()
    cur = get_dict_cursor(conn)
    cur.execute(
        "SELECT user_id FROM collections WHERE collection_id = %s",
        (collection_id,),
    )
    col = cur.fetchone()
    if not col:
        cur.close()
        conn.close()
        abort(404)

    is_owner = user["user_id"] == col["user_id"]
    is_admin_user = user.get("is_admin")

    if not (is_owner or is_admin_user):
        cur.close()
        conn.close()
        flash("Bu koleksiyondan oyun silme yetkin yok.", "danger")
        return redirect(url_for("home"))

    cur2 = conn.cursor()
    cur2.execute(
        """
        DELETE FROM collection_games
        WHERE collection_id = %s AND game_id = %s
        """,
        (collection_id, game_id),
    )
    conn.commit()
    cur2.close()
    cur.close()
    conn.close()

    flash("Oyun koleksiyondan çıkarıldı.", "info")
    return redirect(url_for("collection_detail", collection_id=collection_id))

@app.route("/game/<int:game_id>/add-to-collections", methods=["POST"])
@login_required
def add_game_to_collections(game_id):
    """
    Game detail sayfasındaki formdan, bir oyunu
    kullanıcının seçtiği birden fazla koleksiyona ekler.
    """
    user = g.current_user
    selected_ids = request.form.getlist("collection_ids")

    if not selected_ids:
        flash("Lütfen en az bir koleksiyon seç.", "warning")
        return redirect(url_for("game_detail", game_id=game_id))

    conn = get_connection()
    cur = get_dict_cursor(conn)

    cur.execute(
        "SELECT COUNT(*) AS cnt FROM games WHERE game_id = %s",
        (game_id,),
    )
    row = cur.fetchone()
    if not row or row["cnt"] == 0:
        cur.close()
        conn.close()
        abort(404)

    cur.execute(
        "SELECT collection_id FROM collections WHERE user_id = %s",
        (user["user_id"],),
    )
    owned_rows = cur.fetchall()
    owned_ids = {r["collection_id"] for r in owned_rows}

    to_insert_ids = []
    for cid_raw in selected_ids:
        try:
            cid = int(cid_raw)
        except ValueError:
            continue
        if cid in owned_ids:
            to_insert_ids.append(cid)

    if not to_insert_ids:
        cur.close()
        conn.close()
        flash("Seçtiğin koleksiyonlara ekleme yetkin yok.", "danger")
        return redirect(url_for("game_detail", game_id=game_id))

    cur2 = conn.cursor()
    for cid in to_insert_ids:
        cur2.execute(
            """
            INSERT IGNORE INTO collection_games (collection_id, game_id)
            VALUES (%s, %s)
            """,
            (cid, game_id),
        )
    conn.commit()
    cur2.close()
    cur.close()
    conn.close()

    flash("Oyun seçtiğin koleksiyonlara eklendi.", "success")
    return redirect(url_for("game_detail", game_id=game_id))


# -----------------------
# GAME ADMIN (ADMIN)
# -----------------------

@app.route("/admin/games/new", methods=["GET", "POST"])
@admin_required
def admin_game_create():

    if request.method == "POST":
        game_id_raw = request.form.get("game_id", "").strip()
        name = request.form.get("name", "").strip()
        price_raw = request.form.get("price", "").strip()
        release_raw = request.form.get("release_date", "").strip()
        description = request.form.get("description")
        developer_id_raw = request.form.get("developer_id", "").strip()

        if not game_id_raw or not name:
            flash("Game ID ve Name zorunlu.", "danger")
            return redirect(url_for("admin_game_create"))

        try:
            game_id = int(game_id_raw)
        except ValueError:
            flash("Game ID tamsayı olmalı.", "danger")
            return redirect(url_for("admin_game_create"))

        price = None
        if price_raw != "":
            try:
                price = float(price_raw)
            except ValueError:
                flash("Fiyat geçerli bir sayı olmalı.", "danger")
                return redirect(url_for("admin_game_create"))

        release_date = None
        if release_raw != "":
            release_date = release_raw

        developer_id = None
        if developer_id_raw != "":
            try:
                developer_id = int(developer_id_raw)
            except ValueError:
                flash("Developer ID tamsayı olmalı.", "danger")
                return redirect(url_for("admin_game_create"))

        conn = get_connection()
        cur = conn.cursor()

        try:
            cur.execute(
                """
                INSERT INTO games (game_id, name, release_date, price, developer_id, description)
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (game_id, name, release_date, price, developer_id, description),
            )
            conn.commit()
        except mysql.connector.IntegrityError:
            conn.rollback()
            cur.close()
            conn.close()
            flash("Bu Game ID zaten kullanılıyor (veya başka bir constraint bozuldu).", "danger")
            return redirect(url_for("admin_game_create"))

        cur.close()
        conn.close()

        flash("Yeni oyun oluşturuldu.", "success")
        return redirect(url_for("admin_game_list"))

    return render_template("game_create.html")


@app.route("/admin/games")
@admin_required
def admin_game_list():

    page = request.args.get("page", 1, type=int)
    per_page = 50
    offset = (page - 1) * per_page

    q = request.args.get("q", "").strip()

    conn = get_connection()
    cur = get_dict_cursor(conn)

    if q:
        pattern = f"%{q}%"
        cur.execute(
            "SELECT COUNT(*) AS cnt FROM games WHERE name LIKE %s",
            (pattern,),
        )
        row = cur.fetchone()
        total = row["cnt"] if row else 0

        cur.execute(
            """
            SELECT g.game_id, g.name, g.release_date, g.price,
                   d.developer_name
            FROM games g
            LEFT JOIN developers d ON g.developer_id = d.developer_id
            WHERE g.name LIKE %s
            ORDER BY g.release_date DESC, g.game_id
            LIMIT %s OFFSET %s
            """,
            (pattern, per_page, offset),
        )
    else:
        cur.execute("SELECT COUNT(*) AS cnt FROM games")
        row = cur.fetchone()
        total = row["cnt"] if row else 0

        cur.execute(
            """
            SELECT g.game_id, g.name, g.release_date, g.price,
                   d.developer_name
            FROM games g
            LEFT JOIN developers d ON g.developer_id = d.developer_id
            ORDER BY g.release_date DESC, g.game_id
            LIMIT %s OFFSET %s
            """,
            (per_page, offset),
        )

    items = cur.fetchall()
    cur.close()
    conn.close()

    games = Pagination(items, page, per_page, total)

    return render_template("admin_game_list.html", games=games, q=q)


@app.route("/games/<int:game_id>/edit", methods=["GET", "POST"])
@admin_required
def game_update(game_id):

    conn = get_connection()
    cur = get_dict_cursor(conn)

    cur.execute(
        """
        SELECT g.game_id, g.name, g.release_date, g.price,
               g.description, d.developer_name
        FROM games g
        LEFT JOIN developers d ON g.developer_id = d.developer_id
        WHERE g.game_id = %s
        """,
        (game_id,),
    )
    game = cur.fetchone()
    if not game:
        cur.close()
        conn.close()
        abort(404)

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        price_raw = request.form.get("price", "").strip()
        release_raw = request.form.get("release_date", "").strip()
        description = request.form.get("description")

        if not name:
            flash("Oyun adı boş olamaz.", "danger")
            cur.close()
            conn.close()
            return redirect(url_for("game_update", game_id=game_id))

        price = None
        if price_raw != "":
            try:
                price = float(price_raw)
            except ValueError:
                flash("Fiyat geçerli bir sayı olmalı.", "danger")
                cur.close()
                conn.close()
                return redirect(url_for("game_update", game_id=game_id))

        release_date = None
        if release_raw != "":
            release_date = release_raw

        cur2 = conn.cursor()
        cur2.execute(
            """
            UPDATE games
            SET name = %s,
                price = %s,
                release_date = %s,
                description = %s
            WHERE game_id = %s
            """,
            (name, price, release_date, description, game_id),
        )
        conn.commit()
        cur2.close()
        cur.close()
        conn.close()

        flash("Oyun bilgileri güncellendi.", "success")
        return redirect(url_for("admin_game_list"))

    cur.close()
    conn.close()
    return render_template("game_edit.html", game=game)


@app.route("/games/<int:game_id>/delete")
@admin_required
def game_delete(game_id):

    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "DELETE FROM games WHERE game_id = %s",
        (game_id,),
    )
    conn.commit()
    cur.close()
    conn.close()
    flash("Oyun silindi.", "info")
    return redirect(url_for("admin_game_list"))


# -----------------------
# GAME - TAG RELATION (GAME_TAGS)
# -----------------------


@app.route("/games/<int:game_id>/tags/add", methods=["POST"])
@admin_required
def add_tag_to_game(game_id):

    tag_id = request.form.get("tag_id")
    if not tag_id:
        return redirect(url_for("game_detail", game_id=game_id))

    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT IGNORE INTO game_tags (game_id, tag_id)
        VALUES (%s, %s)
        """,
        (game_id, tag_id),
    )
    conn.commit()
    cur.close()
    conn.close()

    return redirect(url_for("game_detail", game_id=game_id))


@app.route("/games/<int:game_id>/tags/<int:tag_id>/remove")
@admin_required
def remove_tag_from_game(game_id, tag_id):

    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        DELETE FROM game_tags
        WHERE game_id = %s AND tag_id = %s
        """,
        (game_id, tag_id),
    )
    conn.commit()
    cur.close()
    conn.close()

    return redirect(url_for("game_detail", game_id=game_id))
@app.route("/reports/developer-stats")
@admin_required
def report_developer_stats():

    page = request.args.get("page", 1, type=int)
    per_page = 20
    offset = (page - 1) * per_page

    conn = get_connection()
    cur = get_dict_cursor(conn)

    # TOTAL
    cur.execute("SELECT COUNT(*) AS cnt FROM games")
    total = cur.fetchone()["cnt"]
    total_pages = (total + per_page - 1) // per_page

    # -------- TOTAL COUNT (developer sayısı) --------
    cur.execute("SELECT COUNT(*) AS cnt FROM developers")
    total = cur.fetchone()["cnt"]

    # -------- MAIN QUERY (LIMIT + OFFSET) --------
    cur.execute("""
        SELECT
            d.developer_id,
            d.developer_name,

            COUNT(DISTINCT g.game_id) AS game_count,
            AVG(r.review_score) AS avg_review_score,
            COUNT(DISTINCT r.review_id) AS review_count,

            COUNT(DISTINCT gc.category_id) AS category_count,
            COUNT(DISTINCT gt.tag_id) AS tag_count,

            -- Nested (correlated) subquery
            (
                SELECT COUNT(*)
                FROM achievements a
                JOIN games g2 ON a.game_id = g2.game_id
                WHERE g2.developer_id = d.developer_id
            ) AS achievement_count

        FROM developers d
        LEFT JOIN games g            ON d.developer_id = g.developer_id
        LEFT JOIN reviews r          ON g.game_id = r.game_id
        LEFT JOIN game_categories gc ON g.game_id = gc.game_id
        LEFT JOIN game_tags gt       ON g.game_id = gt.tag_id

        GROUP BY d.developer_id, d.developer_name
        ORDER BY game_count DESC
        LIMIT %s OFFSET %s
    """, (per_page, offset))

    rows = cur.fetchall()

    cur.close()
    conn.close()

    pagination = {
        "page": page,
        "pages": total_pages,
        "per_page": per_page,
        "has_prev": page > 1,
        "has_next": page < total_pages,
        "prev_page": page - 1,
        "next_page": page + 1
    }

    return render_template(
        "report_developer_stats.html",
        rows=rows,
        pagination=pagination
    )
@app.route("/reports/top-games")


def report_top_games():

    page = request.args.get("page", 1, type=int)
    per_page = 20
    offset = (page - 1) * per_page

    conn = get_connection()
    cur = get_dict_cursor(conn)

    # TOTAL
    cur.execute("SELECT COUNT(*) AS cnt FROM games")
    total = cur.fetchone()["cnt"]
    total_pages = (total + per_page - 1) // per_page

    # DATA
    cur.execute("""
        SELECT
            g.game_id,
            g.name AS game_name,
            COALESCE(rv.avg_score, 0) AS avg_score,
            COALESCE(rv.review_count, 0) AS review_count,
            COALESCE(cat.category_count, 0) AS category_count,
            COALESCE(tg.tag_count, 0) AS tag_count,
            (
                SELECT COUNT(*)
                FROM achievements a
                WHERE a.game_id = g.game_id
            ) AS achievement_count
        FROM games g
        LEFT JOIN (
            SELECT game_id, AVG(review_score) AS avg_score, COUNT(*) AS review_count
            FROM reviews
            GROUP BY game_id
        ) rv ON g.game_id = rv.game_id
        LEFT JOIN (
            SELECT game_id, COUNT(DISTINCT category_id) AS category_count
            FROM game_categories
            GROUP BY game_id
        ) cat ON g.game_id = cat.game_id
        LEFT JOIN (
            SELECT game_id, COUNT(DISTINCT tag_id) AS tag_count
            FROM game_tags
            GROUP BY game_id
        ) tg ON g.game_id = tg.game_id
        ORDER BY avg_score DESC
        LIMIT %s OFFSET %s
    """, (per_page, offset))

    rows = cur.fetchall()
    cur.close()
    conn.close()

    pagination = {
        "page": page,
        "pages": total_pages,
        "per_page": per_page,
        "has_prev": page > 1,
        "has_next": page < total_pages,
        "prev_page": page - 1,
        "next_page": page + 1
    }

    return render_template(
        "report_top_games.html",
        rows=rows,
        pagination=pagination
    )


if __name__ == "__main__":
    app.run(debug=True)
