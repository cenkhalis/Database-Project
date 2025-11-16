import pandas as pd

df = pd.read_csv("../data/steam_reviews.csv")

games = {}
reviews = []

for i, row in df.iterrows():

    game_id = int(row["app_id"])
    game_name = row["app_name"].replace("'", "''")


    if game_id not in games:
        games[game_id] = game_name


    review_text = row["review_text"].replace("'", "''")
    review_score = int(row["review_score"])
    review_vote = int(row["review_votes"])

    reviews.append(
        f"({game_id}, '{review_text}', {review_score}, {review_vote})"
    )


games_sql = "INSERT INTO GAMES (game_id, game_name) VALUES\n"
games_sql += ",\n".join(
    f"({gid}, '{gname}')" for gid, gname in games.items()
)
games_sql += ";"


reviews_sql = """
INSERT INTO REVIEWS (game_id, review_text, review_score, review_vote) VALUES
"""
reviews_sql += ",\n".join(reviews) + ";"

print("\n--- GAMES SQL ---\n")
print(games_sql)

print("\n--- REVIEWS SQL ---\n")
print(reviews_sql)
