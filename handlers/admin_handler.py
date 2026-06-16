"""Admin-specific callbacks."""
from aiogram import Router, F
from aiogram.types import CallbackQuery

import db
from keyboards.inline import back_menu

router = Router()


async def _require_admin(cb: CallbackQuery) -> dict | None:
    user = await db.get_linked_user(cb.from_user.id)
    if not user:
        await cb.answer("Спочатку /link", show_alert=True)
        return None
    if user["role"] != "admin" and not user.get("is_superuser"):
        await cb.answer("Цей розділ лише для адміністраторів.", show_alert=True)
        return None
    return user


# ── Statistics ────────────────────────────────────────────────────────────────

@router.callback_query(F.data == "stats")
async def cb_stats(cb: CallbackQuery):
    user = await _require_admin(cb)
    if not user:
        return

    s = await db.get_system_stats()
    text = (
        "📊 *Статистика системи*\n\n"
        f"👥 Всього користувачів:  *{s.get('total_users', 0)}*\n"
        f"🙋 Волонтерів:           *{s.get('volunteers', 0)}*\n"
        f"🗂 Організаторів:        *{s.get('organisers', 0)}*\n\n"
        f"📅 Проєктів:             *{s.get('total_projects', 0)}*\n"
        f"⏳ Заявок в очікуванні: *{s.get('pending_requests', 0)}*\n"
        f"✅ Відпрацьовано:        *{s.get('completed_requests', 0)}*\n\n"
        f"🚨 Скарг:               *{s.get('complaints', 0)}*"
    )
    await cb.message.edit_text(text, parse_mode="Markdown",
                               reply_markup=back_menu("admin"))
    await cb.answer()


# ── Complaints ────────────────────────────────────────────────────────────────

@router.callback_query(F.data == "complaints")
async def cb_complaints(cb: CallbackQuery):
    user = await _require_admin(cb)
    if not user:
        return

    complaints = await db.get_complaints(limit=10)
    if not complaints:
        text = "✅ Скарг немає."
    else:
        lines = ["🚨 *Скарги на волонтерів:*\n"]
        for c in complaints:
            date_str = c["date_requested"].strftime("%d.%m.%Y") if c["date_requested"] else "—"
            name = c["volunteer_name"].strip() or c["volunteer_username"]
            report = (c["organizer_report"] or "")[:150]
            lines.append(
                f"▪️ *{name}* (@{c['volunteer_username']})\n"
                f"   Подія: «{c['event_name']}»  📅 {date_str}\n"
                f"   💬 _{report}_"
            )
        text = "\n\n".join(lines)

    await cb.message.edit_text(text, parse_mode="Markdown",
                               reply_markup=back_menu("admin"))
    await cb.answer()
