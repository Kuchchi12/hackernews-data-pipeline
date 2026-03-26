import asyncio
import aiohttp

from logger import logger

from api import get_new_stories, get_top_stories, get_item
from users import get_user_karma

from database import (
    insert_post,
    save_snapshot,
    save_rank,
    get_recent_posts,
    build_ready_datasets
)


FETCH_BATCH = 200


async def collect_new_posts(session):

    try:

        ids = await get_new_stories(session)
        ids = ids[:FETCH_BATCH]

        tasks = [get_item(session, pid) for pid in ids]

        for task in asyncio.as_completed(tasks):

            try:

                item = await task

                if not item:
                    continue

                if item.get("type") != "story":
                    continue

                if item.get("deleted") or item.get("dead"):
                    continue

                username = item.get("by")

                karma = await get_user_karma(session, username)

                insert_post(item, karma)

                logger.info(f"new post collected: {item['id']}")

            except Exception as e:

                logger.error(f"collect error: {e}")

    except Exception as e:

        logger.error(f"collect_new_posts failure: {e}")


async def track_engagement(session):

    posts = get_recent_posts()

    tasks = [get_item(session, pid) for pid in posts]

    for task in asyncio.as_completed(tasks):

        try:

            item = await task

            if not item:
                continue

            post_id = item["id"]

            score = item.get("score", 0)
            comments = item.get("descendants", 0)

            save_snapshot(post_id, score, comments)

        except Exception as e:

            logger.error(f"engagement error: {e}")


async def track_rank(session):

    try:

        ids = await get_top_stories(session)

        rank_map = {pid: rank for rank, pid in enumerate(ids, start=1)}

        posts = get_recent_posts()

        for post_id in posts:

            if post_id in rank_map:

                save_rank(post_id, rank_map[post_id])

    except Exception as e:

        logger.error(f"rank tracking error: {e}")


async def dataset_builder():

    try:

        build_ready_datasets()

        logger.info("dataset builder executed")

    except Exception as e:

        logger.error(f"dataset build error: {e}")


async def main():

    async with aiohttp.ClientSession() as session:

        logger.info("crawler started")

        while True:

            await collect_new_posts(session)

            await track_engagement(session)

            await track_rank(session)

            await dataset_builder()

            await asyncio.sleep(120)


if __name__ == "__main__":

    asyncio.run(main())