import os 
from flask import Flask, render_template, request
from flask_sqlalchemy import SQLAlchemy

basedir = os.path.abspath(os.path.dirname(__file__))

app = Flask(__name__)

app.config["SQLALCHEMY_DATABASE_URI"] = 'sqlite:///' + os.path.join(basedir, 'project.db')
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
db = SQLAlchemy(app)

# --- 1. OYUN TABLOSU ---
class Game(db.Model):
    __tablename__ = "games"
    game_id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(255), nullable=False, index=True)
    release_date = db.Column(db.Date)
    price = db.Column(db.Numeric(10, 2))
    image_url = db.Column(db.String(500))
    description = db.Column(db.Text) # İlerde kullanırız diye dursun

    # İlişkiler
    reviews = db.relationship('Review', backref='game', lazy=True, cascade="all, delete-orphan")
    
    # KATEGORİLER (Single-player, Multi-player gibi teknik özellikler)
    categories = db.relationship('Category', secondary='game_categories', backref='games')
    
    # ETİKETLER (Action, Indie, RPG gibi türler)
    tags = db.relationship('Tag', secondary='game_tags', backref='games')

# --- 2. KATEGORİ YAPISI (steam.csv'den gelecek) ---
class Category(db.Model):
    __tablename__ = "categories"
    category_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    category_name = db.Column(db.String(255), nullable=False, unique=True)

class GameCategory(db.Model):
    __tablename__ = "game_categories"
    game_id = db.Column(db.Integer, db.ForeignKey("games.game_id"), primary_key=True)
    category_id = db.Column(db.Integer, db.ForeignKey("categories.category_id"), primary_key=True)

# --- 3. ETİKET YAPISI (steamspy_tag_data.csv'den gelecek) ---
class Tag(db.Model):
    __tablename__ = "tags"
    tag_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    tag_name = db.Column(db.String(255), nullable=False, unique=True)

class GameTag(db.Model):
    __tablename__ = "game_tags"
    game_id = db.Column(db.Integer, db.ForeignKey("games.game_id"), primary_key=True)
    tag_id = db.Column(db.Integer, db.ForeignKey("tags.tag_id"), primary_key=True)

# --- 4. YORUMLAR ---
class Review(db.Model):
    __tablename__ = "reviews"
    review_id = db.Column(db.Integer, primary_key=True)
    game_id = db.Column(db.Integer, db.ForeignKey('games.game_id'), nullable=False)
    review_text = db.Column(db.Text, nullable=False)
    review_score = db.Column(db.Integer)
    review_vote = db.Column(db.Integer)

@app.context_processor
def inject_nav_data():
    try:
        # Limitleri kaldırdık (.all() dedik)
        # Çünkü arama yapınca hepsinin içinde aramasını istiyoruz.
        nav_tags = Tag.query.order_by(Tag.tag_name).all()
        nav_categories = Category.query.order_by(Category.category_name).all()
    except:
        nav_tags = []
        nav_categories = []
        
    return dict(nav_tags=nav_tags, nav_categories=nav_categories)

# --- ROUTES (Linklerin Çalışması) ---
@app.route("/")
def home():
    # URL'den sayfa numarasını al (Yoksa 1. sayfa varsay)
    page = request.args.get('page', 1, type=int)
    
    # Sayfa başına kaç oyun gösterilsin? (Grid yapısına uygun olsun diye 24 seçtim)
    per_page = 24 
    
    # .all() yerine .paginate() kullanıyoruz
    # Oyunları isme göre sıralarsak daha düzenli durur
    pagination = Game.query.order_by(Game.name).paginate(page=page, per_page=per_page, error_out=False)
    
    # index.html'e artık liste değil, 'pagination' objesi gönderiyoruz
    return render_template("index.html", games=pagination)

@app.route("/game/<int:id>")
def game_detail(id):
    game = Game.query.get_or_404(id)
    return render_template("game_detail.html", game=game)

# Route 1: Tag'e tıklanırsa (Örn: Action)
@app.route("/tag/<int:tag_id>")
def tag_detail(tag_id):
    tag = Tag.query.get_or_404(tag_id)
    # Başlık ve oyun listesini gönder
    return render_template("category_detail.html", title=f"Tag: {tag.tag_name}", games=tag.games)

# Route 2: Category'ye tıklanırsa (Örn: Single-player)
@app.route("/category/<int:category_id>")
def category_detail(category_id):
    category = Category.query.get_or_404(category_id)
    # Aynı HTML şablonunu kullanıyoruz ama başlık farklı
    return render_template("category_detail.html", title=f"Category: {category.category_name}", games=category.games)

if __name__ == "__main__":
    with app.app_context():
        db.create_all()
        
        from load_games import load_games
        from load_tags import load_tags
        from load_games_media import load_game_images
        from load_reviews import load_reviews # <--- Burayı eklemeyi unutma
        
        # 1. Oyunlar
        if Game.query.first() is None:
            load_games()
            load_game_images()
        
        # 2. Etiketler
        if Tag.query.first() is None:
            load_tags()

        # 3. Yorumlar (Eğer hiç yorum yoksa yükle)
        if Review.query.first() is None:
            load_reviews() # <--- Bu fonksiyon çalışacak

    app.run(debug=True)
