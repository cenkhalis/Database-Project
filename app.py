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
    description = db.Column(db.Text) 

    # İlişkiler
    reviews = db.relationship('Review', backref='game', lazy=True, cascade="all, delete-orphan")
    
    # KATEGORİLER
    categories = db.relationship('Category', secondary='game_categories', backref='games')
    
    # ETİKETLER
    tags = db.relationship('Tag', secondary='game_tags', backref='games')

        # ACHIEVEMENTS
    achievements = db.relationship(
        "Achievement",
        backref="game",
        lazy=True,
        cascade="all, delete-orphan"
    )


# --- 2. KATEGORİ YAPISI ---
class Category(db.Model):
    __tablename__ = "categories"
    category_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    category_name = db.Column(db.String(255), nullable=False, unique=True)

class GameCategory(db.Model):
    __tablename__ = "game_categories"
    game_id = db.Column(db.Integer, db.ForeignKey("games.game_id"), primary_key=True)
    category_id = db.Column(db.Integer, db.ForeignKey("categories.category_id"), primary_key=True)

# --- 3. ETİKET YAPISI ---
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


# --- 5. ACHIEVEMENTS ---
class Achievement(db.Model):
    __tablename__ = "achievements"
    achievement_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    game_id = db.Column(db.Integer, db.ForeignKey("games.game_id"), nullable=False)
    achievement_name = db.Column(db.String(255), nullable=False)
    description = db.Column(db.Text)
    rarity = db.Column(db.Numeric(5, 2))  

# --- 6. DEVELOPERS ---
class Developer(db.Model):
    __tablename__ = "developers"
    developer_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    developer_name = db.Column(db.String(255), nullable=False, unique=True)
    products = db.Column(db.Integer, nullable=True)
    rating = db.Column(db.Float, nullable=True)

    def __repr__(self):
        return f"<Developer {self.developer_name}>"






@app.context_processor
def inject_nav_data():
    try:
        nav_tags = Tag.query.order_by(Tag.tag_name).all()
        nav_categories = Category.query.order_by(Category.category_name).all()
    except:
        nav_tags = []
        nav_categories = []
        
    return dict(nav_tags=nav_tags, nav_categories=nav_categories)

# --- ROUTES ---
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

if __name__ == "__main__":
    with app.app_context():
        db.create_all()
        
        from load_games import load_games
        from load_tags import load_tags
        from load_games_media import load_game_images
        from load_reviews import load_reviews
        from load_achievements import load_achievements
 
       

        if Game.query.first() is None:
            load_games()
            load_game_images()
        
        if Tag.query.first() is None:
            load_tags()

        if Review.query.first() is None:
            load_reviews() 
            
        if Achievement.query.first() is None:
            load_achievements()

    app.run(debug=True)
