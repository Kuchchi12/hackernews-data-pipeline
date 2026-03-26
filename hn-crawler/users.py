from datetime import datetime, timedelta, timezone

from api import get_user
from database import db_get_user, save_user, update_user
from logger import logger


async def get_user_karma(session, username):

    user = db_get_user(username)

    if user is None:

        try:

            data = await get_user(session, username)
            if not data:
                return 0

            karma = data.get("karma", 0)

            save_user(username, karma)

            return karma

        except Exception as e:

            logger.error(f"user fetch failed: {username} | {e}")

            return 0

    last_fetched = user[2]
    karma = user[1]

    if last_fetched < datetime.now(timezone.utc) - timedelta(hours=24):

        try:

            data = await get_user(session, username)

            karma = data.get("karma", karma)

            update_user(username, karma)

        except Exception as e:

            logger.error(f"user refresh failed: {username} | {e}")

    return karma