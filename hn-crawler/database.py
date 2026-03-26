import psycopg2
from datetime import datetime, timezone

from urllib.parse import urlparse

conn = psycopg2.connect(
    dbname="hn",
    user="postgres",
    password="password",
    host="postgres",
    port=5432
)

cur = conn.cursor()


def insert_post(item, karma):
    try:
        cur.execute(
            """
            INSERT INTO posts
            (post_id,title,author,author_karma,created_time,url,initial_score,initial_comments, dataset_built)
            VALUES (%s,%s,%s,%s,to_timestamp(%s),%s,%s,%s,%s)
            ON CONFLICT (post_id) DO NOTHING
            """,
            (
                item["id"],
                item.get("title"),
                item.get("by"),
                karma,
                item.get("time"),
                item.get("url"),
                item.get("score",0),
                item.get("descendants",0),
                False
            )
        )
        conn.commit()
    except Exception:

        conn.rollback()
        raise


def save_snapshot(post_id, score, comments):
    try:
        cur.execute(
            """
            INSERT INTO engagement_snapshots (post_id,timestamp,score,comments)
            VALUES (%s,%s,%s,%s)
            """,
            (post_id, datetime.now(timezone.utc) , score, comments)
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise


def save_rank(post_id, rank):
    try:
        cur.execute(
            """
            INSERT INTO rank_snapshots (post_id,timestamp,rank)
            VALUES (%s,%s,%s)
            """,
            (post_id, datetime.now(timezone.utc), rank)
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise

def db_get_user(username):
    cur.execute(
        "SELECT username, karma, last_fetched FROM users WHERE username=%s",
        (username,)
    )
    return cur.fetchone()


def save_user(username, karma):
    try:
        cur.execute(
            """
            INSERT INTO users (username, karma, last_fetched)
            VALUES (%s, %s, NOW())
            """,
            (username, karma)
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise



def update_user(username, karma):
    try:
        cur.execute(
            """
            UPDATE users
            SET karma=%s, last_fetched=NOW()
            WHERE username=%s
            """,
            (karma, username)
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise

def get_recent_posts():

    cur.execute(
        """
        SELECT post_id
        FROM posts
        WHERE created_time > NOW() - INTERVAL '48 hours'
        """
    )

    return [row[0] for row in cur.fetchall()]

# to be used for final dataset table

def get_best_rank(post_id):

    cur.execute(
        """
        SELECT COALESCE(MIN(rank), 501)
        FROM rank_snapshots
        WHERE post_id = %s;
        """,
        (post_id,)
    )

    return cur.fetchone()[0]

def get_engagement_after_hours(post_id, minutes):

    cur.execute(
        """
        SELECT score, comments
        FROM engagement_snapshots s
        JOIN posts p ON s.post_id = p.post_id
        WHERE s.post_id = %s
        AND s.timestamp >= p.created_time + (%s * INTERVAL '1 minute')
        ORDER BY s.timestamp
        LIMIT 1
        """,
        (post_id, minutes)
    )

    return cur.fetchone()

# dataset table creation
def build_dataset_row(post_id):
    try:

        # get base post info
        cur.execute(
            """
            SELECT title, author_karma, url
            FROM posts
            WHERE post_id = %s
            """,
            (post_id,)
        )

        row = cur.fetchone()
        if not row:
            return False

        title, author_karma, url = row

        domain = None
        if url:
            domain = urlparse(url).netloc


        s30 = get_engagement_after_hours(post_id, 30)
        s60 = get_engagement_after_hours(post_id, 60)
        s120 = get_engagement_after_hours(post_id, 120)
        s1440 = get_engagement_after_hours(post_id, 1440)

        best_rank = get_best_rank(post_id)

        if not s1440:
            return False


        cur.execute(
            """
            INSERT INTO dataset
            (
                post_id,
                title,
                author_karma,
                domain,
                score_30min,
                score_1h,
                score_2h,
                comments_30min,
                comments_1h,
                comments_2h,
                score_24h,
                comments_24h,
                best_rank
            )
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
            """,
            (
                post_id,
                title,
                author_karma,
                domain,
                s30[0] if s30 else None,
                s60[0] if s60 else None,
                s120[0] if s120 else None,
                s30[1] if s30 else None,
                s60[1] if s60 else None,
                s120[1] if s120 else None,
                s1440[0],
                s1440[1],
                best_rank
            )
        )

        conn.commit()
        return True
    except Exception:
        conn.rollback()
        raise


#update 
def build_ready_datasets():
    try:

        cur.execute(
            """
            SELECT post_id
            FROM posts
            WHERE dataset_built = FALSE
            AND created_time < NOW() - INTERVAL '24 hours'
            """
        )

        posts = [row[0] for row in cur.fetchall()]

        for post_id in posts:

            created = build_dataset_row(post_id)

            if created:
                cur.execute(
                    """
                    UPDATE posts
                    SET dataset_built = TRUE
                    WHERE post_id = %s
                    """,
                    (post_id,)
                )

        conn.commit()
    except Exception:
        conn.rollback()
        raise