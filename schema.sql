CREATE TABLE posts (
    post_id BIGINT PRIMARY KEY,
    title TEXT,
    author TEXT,
    author_karma INT,
    created_time TIMESTAMPTZ,
    url TEXT,
    initial_score INT,
    initial_comments INT,
    dataset_built BOOLEAN
);

CREATE TABLE engagement_snapshots (
    id SERIAL PRIMARY KEY,
    post_id BIGINT,
    timestamp TIMESTAMPTZ,
    score INT,
    comments INT
);

CREATE TABLE rank_snapshots (
    id SERIAL PRIMARY KEY,
    post_id BIGINT,
    timestamp TIMESTAMPTZ,
    rank INT
);

CREATE TABLE users (
    username TEXT PRIMARY KEY,
    karma INT,
    last_fetched TIMESTAMPTZ
);

CREATE TABLE dataset (

    post_id BIGINT PRIMARY KEY,

    title TEXT,
    author_karma INT,
    domain TEXT,

    score_30min INT,
    score_1h INT,
    score_2h INT,

    comments_30min INT,
    comments_1h INT,
    comments_2h INT,

    score_24h INT,
    comments_24h INT,

    best_rank INT
);

CREATE INDEX idx_rank_post
ON rank_snapshots(post_id);

CREATE INDEX idx_engagement_post_time
ON engagement_snapshots(post_id, timestamp);