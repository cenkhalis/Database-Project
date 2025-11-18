
CREATE DATABASE PROJECT;
USE STEAM_PROJECT;

CREATE TABLE CATEGORIES
(
    category_id      INT AUTO_INCREMENT,
    category_name    VARCHAR(100) NOT NULL UNIQUE,
    description      TEXT,
    number_of_games  INT CHECK (number_of_games >= 0),

    PRIMARY KEY (category_id)
);


CREATE TABLE REVIEWS
(
    review_id     INT AUTO_INCREMENT,
    game_id       INT,
    review_text   TEXT NOT NULL,
    review_score  TINYINT CHECK,
    review_vote   INT DEFAULT 0,

    PRIMARY KEY (review_id),

    FOREIGN KEY (game_id) REFERENCES GAMES(game_id)
        ON DELETE CASCADE
        ON UPDATE CASCADE
);
CREATE TABLE GAME_CATEGORIES
(
    game_id      INT,
    category_id  INT,
    is_primary   BOOLEAN DEFAULT 0,

    PRIMARY KEY (game_id, category_id),

    FOREIGN KEY (game_id) REFERENCES GAMES(game_id)
        ON DELETE CASCADE
        ON UPDATE CASCADE,

    FOREIGN KEY (category_id) REFERENCES CATEGORIES(category_id)
        ON DELETE CASCADE
        ON UPDATE CASCADE
);


CREATE TABLE CATEGORY_TAGS
(
    category_id  INT,
    tag_id       INT,

    PRIMARY KEY (category_id, tag_id),

    FOREIGN KEY (category_id) REFERENCES CATEGORIES(category_id)
        ON DELETE CASCADE
        ON UPDATE CASCADE,

    FOREIGN KEY (tag_id) REFERENCES TAGS(tag_id)
        ON DELETE CASCADE
        ON UPDATE CASCADE
);


CREATE TABLE USERS
(
    user_id             INT AUTO_INCREMENT,
    username            VARCHAR(100) NOT NULL UNIQUE,
    email               VARCHAR(100) NOT NULL UNIQUE CHECK (email LIKE '%@%' AND LENGTH(email) >= 5),
    join_date           DATETIME DEFAULT CURRENT_TIMESTAMP(),
    country             VARCHAR(100),

    PRIMARY KEY (user_id)
);


CREATE TABLE COLLECTIONS 
(
    collection_id       INT AUTO_INCREMENT,
    user_id             INT,
    collection_name     VARCHAR(100) NOT NULL,
    created_date        DATETIME DEFAULT CURRENT_TIMESTAMP(),
    visibility          BOOLEAN DEFAULT TRUE,

    PRIMARY KEY (collection_id),

    FOREIGN KEY (user_id) REFERENCES USERS(user_id)
        ON DELETE CASCADE
        ON UPDATE CASCADE
);


CREATE TABLE COLLECTION_GAMES
(
    collection_id       INT,       
    game_id             INT,
    added_date          DATETIME DEFAULT CURRENT_TIMESTAMP(),

    PRIMARY KEY (collection_id, game_id),

    FOREIGN KEY (collection_id) REFERENCES COLLECTIONS(collection_id)
        ON DELETE CASCADE
        ON UPDATE CASCADE,

    FOREIGN KEY (game_id) REFERENCES GAMES(game_id)
        ON DELETE CASCADE
        ON UPDATE CASCADE
);

