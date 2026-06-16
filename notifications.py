"""Background loop: polls DB every N seconds and pushes pending notifications."""
import asyncio
import logging

from aiogram import Bot
from aiogram.exceptions import TelegramForbiddenError, TelegramBadRequest

import db
from config import NOTIFICATION_POLL_INTERVAL

logger = logging.getLogger(__name__)


async def notification_loop(bot: Bot):
    logger.info("Notification loop started (interval=%.1fs)", NOTIFICATION_POLL_INTERVAL)
    while True:
        try:
            rows = await db.fetch_pending_notifications()
            if rows:
                sent_ids: list[int] = []
                for row in rows:
                    try:
                        await bot.send_message(
                            chat_id=row["chat_id"],
                            text=row["message"],
                            parse_mode="Markdown",
                        )
                        sent_ids.append(row["id"])
                    except TelegramForbiddenError:
                        # User blocked the bot — mark as sent so we don't retry
                        sent_ids.append(row["id"])
                        await db.unlink_telegram(row["chat_id"])
                        logger.warning("User %s blocked the bot, unlinking.", row["chat_id"])
                    except TelegramBadRequest as e:
                        logger.warning("Bad request for chat %s: %s", row["chat_id"], e)
                        sent_ids.append(row["id"])
                    except Exception as e:
                        logger.error("Failed to send to %s: %s", row["chat_id"], e)

                if sent_ids:
                    await db.mark_notifications_sent(sent_ids)

        except Exception as e:
            logger.error("Notification loop error: %s", e)

        await asyncio.sleep(NOTIFICATION_POLL_INTERVAL)
