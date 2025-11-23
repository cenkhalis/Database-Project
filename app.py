from flask import Flask, render_template
from flask_sqlalchemy import SQLAlchemy

app = Flask(__name__)


app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///project.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)



class Game(db.Model):
    __tablename__ = "games"

    game_id = db.Column(db.Integer, primary_key=True)
    developer_id = db.Column(db.Integer, db.ForeignKey("developers.developer_id"))
    name = db.Column(db.String(255), nullable=False)
    release_date = db.Column(db.String(50))
    price = db.Column(db.Float)


class Review(db.Model):
    __tablename__ = "reviews"
    review_id = db.Column(db.Integer, primary_key=True)
    game_id = db.Column(db.Integer)
    review_text = db.Column(db.Text, nullable=False)
    review_score = db.Column(db.Integer)
    review_vote = db.Column(db.Integer)

class Category(db.Model):
    __tablename__ = "categories"

    category_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    category_name = db.Column(db.String(255), nullable=False)
    description = db.Column(db.Text, nullable=True)
    number_of_games = db.Column(db.Integer)

class GameCategory(db.Model):
    __tablename__ = "game_categories"

    game_id = db.Column(db.Integer, db.ForeignKey("games.game_id"), primary_key=True)
    category_id = db.Column(db.Integer, db.ForeignKey("categories.category_id"), primary_key=True)


with app.app_context():
    db.create_all()

from load_reviews import load_reviews
from load_categories import load_categories
from load_game_categories import load_game_categories  
with app.app_context():
    if Review.query.first() is None:
        load_reviews()
    if Category.query.first() is None:
        load_categories()
    if GameCategory.query.first() is None:
        load_game_categories()


@app.route("/")
def home():
    games = Game.query.limit(4).all()  
    return render_template("home.html", games=games)

@app.route("/game/<int:id>")
def game_detail(id):
    game = Game.query.get(id)

    reviews = Review.query.filter_by(game_id=id).all()

    categories = (
        db.session.query(Category)
        .join(GameCategory, Category.category_id == GameCategory.category_id)
        .filter(GameCategory.game_id == id)
        .all()
    )

    return render_template(
        "game_detail.html",
        game=game,
        reviews=reviews,
        categories=categories
    )

@app.context_processor
def inject_categories():
    all_categories = Category.query.order_by(Category.category_name).all()
    return dict(nav_categories=all_categories)
@app.route("/category/<int:cat_id>")
def category_detail(cat_id):

    category = Category.query.get(cat_id)

    games = (
        db.session.query(Game)
        .join(GameCategory, Game.game_id == GameCategory.game_id)
        .filter(GameCategory.category_id == cat_id)
        .all()
    )

    return render_template("category_detail.html", category=category, games=games)



if __name__ == "__main__":
    app.run(debug=True)
