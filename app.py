import os
from flask import Flask, render_template, request
from flask_sqlalchemy import SQLAlchemy

basedir = os.path.abspath(os.path.dirname(__file__))

app = Flask(__name__)

db_url = os.environ.get('DATABASE_URL')

if db_url:
    if db_url.startswith("postgres://"):
        db_url = db_url.replace("postgres://", "postgresql://", 1)
    
    app.config["SQLALCHEMY_DATABASE_URI"] = db_url
else:
    app.config["SQLALCHEMY_DATABASE_URI"] = 'sqlite:///' + os.path.join(basedir, 'project.db')

app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
db = SQLAlchemy(app)

class Game(db.Model):
    __tablename__ = "games"
    game_id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(255), nullable=False, index=True)
    release_date = db.Column(db.Date)
    price = db.Column(db.Numeric(10, 2))
    image_url = db.Column(db.String(500))
    description = db.Column(db.Text) 

    reviews = db.relationship('Review', backref='game', lazy=True, cascade="all, delete-orphan")
    
    categories = db.relationship('Category', secondary='game_categories', backref='games')
    
    tags = db.relationship('Tag', secondary='game_tags', backref='games')

class Category(db.Model):
    __tablename__ = "categories"
    category_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    category_name = db.Column(db.String(255), nullable=False, unique=True)

class GameCategory(db.Model):
    __tablename__ = "game_categories"
    game_id = db.Column(db.Integer, db.ForeignKey("games.game_id"), primary_key=True)
    category_id = db.Column(db.Integer, db.ForeignKey("categories.category_id"), primary_key=True)

class Tag(db.Model):
    __tablename__ = "tags"
    tag_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    tag_name = db.Column(db.String(255), nullable=False, unique=True)

class GameTag(db.Model):
    __tablename__ = "game_tags"
    game_id = db.Column(db.Integer, db.ForeignKey("games.game_id"), primary_key=True)
    tag_id = db.Column(db.Integer, db.ForeignKey("tags.tag_id"), primary_key=True)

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
        nav_tags = Tag.query.order_by(Tag.tag_name).all()
        nav_categories = Category.query.order_by(Category.category_name).all()
    except:
        nav_tags = []
        nav_categories = []
        
    return dict(nav_tags=nav_tags, nav_categories=nav_categories)

@app.route("/")
def home():
    page = request.args.get('page', 1, type=int)
    
    per_page = 24 
    
    pagination = Game.query.order_by(Game.name).paginate(page=page, per_page=per_page, error_out=False)
    
    return render_template("index.html", games=pagination)

@app.route("/game/<int:id>")
def game_detail(id):
    game = Game.query.get_or_404(id)
    return render_template("game_detail.html", game=game)

@app.route("/tag/<int:tag_id>")
def tag_detail(tag_id):
    tag = Tag.query.get_or_404(tag_id)
    return render_template("category_detail.html", title=f"Tag: {tag.tag_name}", games=tag.games)

@app.route("/category/<int:category_id>")
def category_detail(category_id):
    category = Category.query.get_or_404(category_id)
    return render_template("category_detail.html", title=f"Category: {category.category_name}", games=category.games)

@app.route("/database-setup")
def setup_database():
    if Game.query.first():
        return "Veritabanı zaten dolu, işlem yapılmadı."

    from load_games import load_games
    from load_tags import load_tags
    from load_games_media import load_game_images
    from load_reviews import load_reviews 
    
    try:
        load_games()
        load_game_images()
        load_tags()
        load_reviews()
        return "Harika! Tüm veriler başarıyla yüklendi. Ana sayfaya gidebilirsin."
    except Exception as e:
        return f"Bir hata oluştu: {str(e)}"

with app.app_context():
    db.create_all()

if __name__ == "__main__":
    app.run(debug=True)
