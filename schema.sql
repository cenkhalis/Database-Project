CREATE TABLE developers (
    developer_id   INT AUTO_INCREMENT PRIMARY KEY,
    developer_name VARCHAR(255) NOT NULL UNIQUE,
    products       INT DEFAULT 0 CHECK (products >= 0),
    rating         DECIMAL(5,2) CHECK (rating >= 0 AND rating <= 100)
);

CREATE TABLE games (
    game_id      INT PRIMARY KEY,            
    name         VARCHAR(255) NOT NULL,
    release_date DATE,
    price        DECIMAL(10,2),
    developer_id INT,
    image_url    VARCHAR(500),
    description  TEXT,
    FOREIGN KEY (developer_id) REFERENCES developers(developer_id)
        ON DELETE SET NULL
        ON UPDATE CASCADE
);

CREATE TABLE tags (
    tag_id         INT AUTO_INCREMENT PRIMARY KEY,
    tag_name       VARCHAR(255) NOT NULL UNIQUE,
    description    TEXT,
    number_of_games INT DEFAULT 0 CHECK (number_of_games >= 0)
);

CREATE TABLE categories (
    category_id     INT AUTO_INCREMENT PRIMARY KEY,
    category_name   VARCHAR(100) NOT NULL UNIQUE,
    description     TEXT,
    number_of_games INT DEFAULT 0 CHECK (number_of_games >= 0)
);

CREATE TABLE users (
    user_id       INT AUTO_INCREMENT PRIMARY KEY,
    username      VARCHAR(100) NOT NULL UNIQUE,
    email         VARCHAR(100) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    join_date     DATETIME DEFAULT CURRENT_TIMESTAMP,
    country       VARCHAR(100),
    is_admin	  tinyint(1)   NOT NULL DEFAULT 0
);

CREATE TABLE collections (
    collection_id   INT AUTO_INCREMENT PRIMARY KEY,
    user_id         INT,
    collection_name VARCHAR(100) NOT NULL,
    created_date    DATETIME DEFAULT CURRENT_TIMESTAMP,
    visibility      BOOLEAN DEFAULT TRUE,
    FOREIGN KEY (user_id) REFERENCES users(user_id)
        ON DELETE CASCADE
        ON UPDATE CASCADE
);

CREATE TABLE collection_games (
    collection_id INT,
    game_id       INT,
    added_date    DATETIME DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (collection_id, game_id),
    FOREIGN KEY (collection_id) REFERENCES collections(collection_id)
        ON DELETE CASCADE
        ON UPDATE CASCADE,
    FOREIGN KEY (game_id) REFERENCES games(game_id)
        ON DELETE CASCADE
        ON UPDATE CASCADE
);

CREATE TABLE reviews (
    review_id    INT AUTO_INCREMENT PRIMARY KEY,
    game_id      INT,
    review_text  TEXT NOT NULL,
    review_score TINYINT,
    review_vote  INT DEFAULT 0,
    FOREIGN KEY (game_id) REFERENCES games(game_id)
        ON DELETE CASCADE
        ON UPDATE CASCADE
);

CREATE TABLE game_categories (
    game_id     INT,
    category_id INT,
    is_primary  BOOLEAN DEFAULT 0,
    PRIMARY KEY (game_id, category_id),
    FOREIGN KEY (game_id) REFERENCES games(game_id)
        ON DELETE CASCADE
        ON UPDATE CASCADE,
    FOREIGN KEY (category_id) REFERENCES categories(category_id)
        ON DELETE CASCADE
        ON UPDATE CASCADE
);

CREATE TABLE category_tags (
    category_id INT,
    tag_id      INT,
    PRIMARY KEY (category_id, tag_id),
    FOREIGN KEY (category_id) REFERENCES categories(category_id)
        ON DELETE CASCADE
        ON UPDATE CASCADE,
    FOREIGN KEY (tag_id) REFERENCES tags(tag_id)
        ON DELETE CASCADE
        ON UPDATE CASCADE
);

CREATE TABLE game_tags (
    game_id INT,
    tag_id  INT,
    PRIMARY KEY (game_id, tag_id),
    FOREIGN KEY (game_id) REFERENCES games(game_id)
        ON DELETE CASCADE
        ON UPDATE CASCADE,
    FOREIGN KEY (tag_id) REFERENCES tags(tag_id)
        ON DELETE CASCADE
        ON UPDATE CASCADE
);

CREATE TABLE achievements (
    achievement_id   INT AUTO_INCREMENT PRIMARY KEY,
    game_id          INT,
    achievement_name VARCHAR(255) NOT NULL,
    description      TEXT,
    rarity           DECIMAL(5,2) CHECK (rarity >= 0 AND rarity <= 100),
    FOREIGN KEY (game_id) REFERENCES games(game_id)
        ON DELETE CASCADE
        ON UPDATE CASCADE
);

CREATE TABLE user_achivements (
    user_id        INT,
    achievement_id INT,
    unlocked_date  DATETIME DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (user_id, achievement_id),
    FOREIGN KEY (user_id) REFERENCES users(user_id)
        ON DELETE CASCADE
        ON UPDATE CASCADE,
    FOREIGN KEY (achievement_id) REFERENCES achievements(achievement_id)
        ON DELETE CASCADE
        ON UPDATE CASCADE
);
