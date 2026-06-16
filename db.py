"""Async PostgreSQL access via asyncpg (shares Django's DB)."""
import asyncpg
from config import DATABASE_URL

_pool: asyncpg.Pool | None = None


async def get_pool() -> asyncpg.Pool:
    global _pool
    if _pool is None or _pool._closed:
        _pool = await asyncpg.create_pool(DATABASE_URL, min_size=1, max_size=5)
    return _pool


async def close_pool():
    global _pool
    if _pool and not _pool._closed:
        await _pool.close()
        _pool = None


# ── User / Auth ───────────────────────────────────────────────────────────────

async def get_linked_user(chat_id: int) -> dict | None:
    pool = await get_pool()
    row = await pool.fetchrow(
        """
        SELECT u.id, u.username, u.first_name, u.last_name, u.email,
               p.role, tg.chat_id, tg.is_active
        FROM volunteer_app_telegramuser tg
        JOIN auth_user u ON u.id = tg.user_id
        LEFT JOIN volunteer_app_userprofile p ON p.user_id = u.id
        WHERE tg.chat_id = $1 AND tg.is_active = TRUE
        """,
        chat_id,
    )
    return dict(row) if row else None


async def link_telegram(chat_id: int, user_id: int) -> bool:
    """Link or update a telegram account. Returns True on success."""
    pool = await get_pool()
    try:
        await pool.execute(
            """
            INSERT INTO volunteer_app_telegramuser (chat_id, user_id, is_active, linked_at)
            VALUES ($1, $2, TRUE, NOW())
            ON CONFLICT (user_id) DO UPDATE
                SET chat_id = EXCLUDED.chat_id, is_active = TRUE, linked_at = NOW()
            """,
            chat_id,
            user_id,
        )
        return True
    except Exception:
        return False


async def unlink_telegram(chat_id: int):
    pool = await get_pool()
    await pool.execute(
        "UPDATE volunteer_app_telegramuser SET is_active = FALSE WHERE chat_id = $1",
        chat_id,
    )


# ── Notifications ─────────────────────────────────────────────────────────────

async def fetch_pending_notifications() -> list[asyncpg.Record]:
    pool = await get_pool()
    return await pool.fetch(
        """
        SELECT id, chat_id, message
        FROM volunteer_app_telegramnotification
        WHERE is_sent = FALSE
        ORDER BY created_at
        LIMIT 50
        """
    )


async def mark_notifications_sent(ids: list[int]):
    if not ids:
        return
    pool = await get_pool()
    await pool.execute(
        "UPDATE volunteer_app_telegramnotification SET is_sent = TRUE WHERE id = ANY($1)",
        ids,
    )


# ── Volunteer data ────────────────────────────────────────────────────────────

async def get_open_tasks(limit: int = 10) -> list[asyncpg.Record]:
    pool = await get_pool()
    return await pool.fetch(
        """
        SELECT p.id, p.name, p.location, p.date, p.hours, p.max_volunteers,
               p.current_volunteers,
               u.first_name || ' ' || u.last_name AS organiser_name
        FROM volunteer_app_project p
        JOIN auth_user u ON u.id = p.organiser_id
        WHERE p.date >= NOW()
        ORDER BY p.date
        LIMIT $1
        """,
        limit,
    )


async def get_my_applications(user_id: int) -> list[asyncpg.Record]:
    pool = await get_pool()
    return await pool.fetch(
        """
        SELECT r.id, r.status, r.approved_hours,
               p.name AS event_name, p.date AS event_date, p.hours AS event_hours
        FROM volunteer_app_request r
        JOIN volunteer_app_project p ON p.id = r.event_id
        WHERE r."Volunteer_id" = $1
        ORDER BY r.date_requested DESC
        LIMIT 15
        """,
        user_id,
    )


# ── Organizer data ────────────────────────────────────────────────────────────

async def get_my_events(user_id: int) -> list[asyncpg.Record]:
    pool = await get_pool()
    return await pool.fetch(
        """
        SELECT p.id, p.name, p.date, p.hours,
               p.max_volunteers, p.current_volunteers,
               COUNT(r.id) FILTER (WHERE r.status = 'pending') AS pending_count,
               COUNT(r.id) FILTER (WHERE r.status = 'approved') AS approved_count
        FROM volunteer_app_project p
        LEFT JOIN volunteer_app_request r ON r.event_id = p.id
        WHERE p.organiser_id = $1
        GROUP BY p.id
        ORDER BY p.date DESC
        LIMIT 10
        """,
        user_id,
    )


async def get_pending_applicants(user_id: int) -> list[asyncpg.Record]:
    pool = await get_pool()
    return await pool.fetch(
        """
        SELECT r.id, r.date_requested,
               u.first_name || ' ' || u.last_name AS volunteer_name,
               u.username AS volunteer_username,
               p.name AS event_name
        FROM volunteer_app_request r
        JOIN auth_user u ON u.id = r."Volunteer_id"
        JOIN volunteer_app_project p ON p.id = r.event_id
        WHERE p.organiser_id = $1 AND r.status = 'pending'
        ORDER BY r.date_requested DESC
        LIMIT 15
        """,
        user_id,
    )


# ── Admin data ────────────────────────────────────────────────────────────────

async def get_system_stats() -> dict:
    pool = await get_pool()
    row = await pool.fetchrow(
        """
        SELECT
          (SELECT COUNT(*) FROM auth_user)                                          AS total_users,
          (SELECT COUNT(*) FROM volunteer_app_userprofile WHERE role='volunteer')   AS volunteers,
          (SELECT COUNT(*) FROM volunteer_app_userprofile WHERE role='organiser')   AS organisers,
          (SELECT COUNT(*) FROM volunteer_app_project)                              AS total_projects,
          (SELECT COUNT(*) FROM volunteer_app_request WHERE status='pending')       AS pending_requests,
          (SELECT COUNT(*) FROM volunteer_app_request WHERE status='completed')     AS completed_requests,
          (SELECT COUNT(*) FROM volunteer_app_request WHERE organizer_reported=TRUE) AS complaints
        """
    )
    return dict(row) if row else {}


async def get_complaints(limit: int = 10) -> list[asyncpg.Record]:
    pool = await get_pool()
    return await pool.fetch(
        """
        SELECT r.id, r.organizer_report, r.date_requested,
               u.username AS volunteer_username,
               u.first_name || ' ' || u.last_name AS volunteer_name,
               p.name AS event_name
        FROM volunteer_app_request r
        JOIN auth_user u ON u.id = r."Volunteer_id"
        JOIN volunteer_app_project p ON p.id = r.event_id
        WHERE r.organizer_reported = TRUE
        ORDER BY r.date_requested DESC
        LIMIT $1
        """,
        limit,
    )
