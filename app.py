from flask import Flask, render_template
from flask_sqlalchemy import SQLAlchemy

app = Flask(__name__)


app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///project.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)


class Review(db.Model):
    __tablename__ = "reviews"

    review_id = db.Column(db.Integer, primary_key=True)  
    game_id = db.Column(db.Integer)   
    review_text = db.Column(db.Text, nullable=False)  
    review_score = db.Column(db.Integer)
    review_vote = db.Column(db.Integer) 


class Game(db.Model):
    __tablename__ = "games"

    game_id = db.Column(db.Integer, primary_key=True)
    developer_id = db.Column(db.Integer, db.ForeignKey("developers.developer_id"))
    name = db.Column(db.String(255), nullable=False)
    release_date = db.Column(db.String(50))
    price = db.Column(db.Float)
    
@app.route("/")
def home():
    games = Game.query.limit(4).all()  
    return render_template("home.html", games=games)

@app.route("/game/<int:id>")
def game_detail(id):
    game = Game.query.get(id)
    return render_template("game_detail.html", game=game)


@app.route("/")
def index():
    return "<h1></h1><br><a href='/reviews'>Reviews Table</a>"

@app.route("/reviews")
def reviews_list():
    reviews = Review.query.limit(500).all()   
    return render_template("reviews.html", reviews=reviews)

if __name__ == "__main__":
    with app.app_context():
        db.create_all() 
    app.run(debug=True)
