from flask import Flask, render_template, request, redirect, url_for
from app import app, db, Category, Review, Game, GameCategory, GameTag


# CATEGORY CRUD

@app.route("/categories")
def category_list():
    categories = Category.query.order_by(Category.category_name).all()
    return render_template("category_list.html", categories=categories)

@app.route("/categories/new", methods=["GET", "POST"])
def category_create():
    if request.method == "POST":
        name = request.form["name"]
        description = request.form.get("description")
        new_category = Category(category_name=name, description=description)
        db.session.add(new_category)
        db.session.commit()
        return redirect("/categories")
    return render_template("category_create.html")

@app.route("/categories/<int:id>")
def category_read(id):
    category = Category.query.get_or_404(id)
    games = Game.query.join(GameCategory).filter(GameCategory.category_id == id).all()
    return render_template("category_detail.html", category=category, games=games)

@app.route("/categories/<int:id>/edit", methods=["GET", "POST"])
def category_update(id):
    category = Category.query.get_or_404(id)
    if request.method == "POST":
        category.category_name = request.form["name"]
        category.description = request.form.get("description")
        db.session.commit()
        return redirect(f"/categories/{id}")
    return render_template("category_edit.html", category=category)

@app.route("/categories/<int:id>/delete")
def category_delete(id):
    category = Category.query.get_or_404(id)
    db.session.delete(category)
    db.session.commit()
    return redirect("/categories")

@app.route("/categories/search")
def category_search():
    q = request.args.get("q", "")
    categories = Category.query.filter(Category.category_name.ilike(f"%{q}%")).all()
    return render_template("category_search.html", categories=categories, q=q)


# CATEGORY  GAME RELATION (GAME_CATEGORIES)


@app.route("/games/<int:game_id>/categories/add", methods=["POST"])
def add_category_to_game(game_id):
    category_id = request.form["category_id"]
    link = GameCategory(game_id=game_id, category_id=category_id)
    db.session.add(link)
    db.session.commit()
    return redirect(f"/game/{game_id}")

@app.route("/games/<int:game_id>/categories/<int:category_id>/remove")
def remove_category_from_game(game_id, category_id):
    link = GameCategory.query.filter_by(game_id=game_id, category_id=category_id).first_or_404()
    db.session.delete(link)
    db.session.commit()
    return redirect(f"/game/{game_id}")


# REVIEW CRUD


@app.route("/game/<int:game_id>/reviews/new", methods=["POST"])
def review_create(game_id):
    text = request.form["text"]
    score = request.form["score"]
    vote = request.form.get("vote")
    new_review = Review(game_id=game_id, review_text=text, review_score=score, review_vote=vote)
    db.session.add(new_review)
    db.session.commit()
    return redirect(f"/game/{game_id}")

@app.route("/reviews/<int:id>")
def review_read(id):
    review = Review.query.get_or_404(id)
    return render_template("review_detail.html", review=review)

@app.route("/reviews/<int:id>/edit", methods=["GET", "POST"])
def review_update(id):
    review = Review.query.get_or_404(id)
    if request.method == "POST":
        review.review_text = request.form["text"]
        review.review_score = request.form["score"]
        review.review_vote = request.form.get("vote")
        db.session.commit()
        return redirect(f"/reviews/{id}")
    return render_template("review_edit.html", review=review)

@app.route("/reviews/<int:id>/delete")
def review_delete(id):
    review = Review.query.get_or_404(id)
    game_id = review.game_id
    db.session.delete(review)
    db.session.commit()
    return redirect(f"/game/{game_id}")

@app.route("/reviews/search")
def review_search():
    q = request.args.get("q", "")
    reviews = Review.query.filter(Review.review_text.ilike(f"%{q}%")).all()
    return render_template("review_search.html", reviews=reviews, q=q)

# TAG  GAME RELATION (GAME_TAGS)


@app.route("/games/<int:game_id>/tags/add", methods=["POST"])
def add_tag_to_game(game_id):
    tag_id = request.form["tag_id"]
    link = GameTag(game_id=game_id, tag_id=tag_id)
    db.session.add(link)
    db.session.commit()
    return redirect(f"/game/{game_id}")

@app.route("/games/<int:game_id>/tags/<int:tag_id>/remove")
def remove_tag_from_game(game_id, tag_id):
    link = GameTag.query.filter_by(game_id=game_id, tag_id=tag_id).first_or_404()
    db.session.delete(link)
    db.session.commit()
    return redirect(f"/game/{game_id}")
