"""Volunteer-specific callbacks."""
from aiogram import Router, F
from aiogram.types import CallbackQuery

import db
from keyboards.inline import back_menu

router = Router()

STATUS_UA = {
    "pending":   "⏳ В очікуванні",
    "approved":  "✅ Схвалено",
    "completed": "🎉 Відпрацьовано",
    "rejected":  "❌ Відхилено",
}


async def _require_volunteer(cb: CallbackQuery) -> dict | None:
    user = await db.get_linked_user(cb.from_user.id)
    if not user:
        await cb.answer("Спочатку прив'яжіть акаунт — /link", show_alert=True)
        return None
    return user


# ── Open tasks ────────────────────────────────────────────────────────────────

@router.callback_query(F.data == "tasks")
async def cb_tasks(cb: CallbackQuery):
    user = await db.get_linked_user(cb.from_user.id)
    if not user:
        await cb.answer("Спочатку /link", show_alert=True)
        return

    tasks = await db.get_open_tasks(limit=10)
    if not tasks:
        text = "📋 Наразі немає відкритих завдань."
    else:
        lines = ["📋 *Відкриті волонтерські завдання:*\n"]
        for t in tasks:
            date_str = t["date"].strftime("%d.%m.%Y") if t["date"] else "—"
            max_v = t["max_volunteers"] or "∞"
            cur_v = t["current_volunteers"] or 0
            lines.append(
                f"▪️ *{t['name']}*\n"
                f"   📅 {date_str}  ⏰ {t['hours']} год  👥 {cur_v}/{max_v}\n"
                f"   📍 {t['location'] or '—'}"
            )
        text = "\n\n".join(lines)

    role = user["role"]
    await cb.message.edit_text(text, parse_mode="Markdown",
                               reply_markup=back_menu(role))
    await cb.answer()


# ── My applications ───────────────────────────────────────────────────────────

@router.callback_query(F.data == "my_apps")
async def cb_my_apps(cb: CallbackQuery):
    user = await _require_volunteer(cb)
    if not user:
        return

    apps = await db.get_my_applications(user["id"])
    if not apps:
        text = "📁 У вас ще немає заявок."
    else:
        lines = ["📁 *Мої заявки:*\n"]
        for a in apps:
            date_str = a["event_date"].strftime("%d.%m.%Y") if a["event_date"] else "—"
            hours = a["approved_hours"] or a["event_hours"]
            status = STATUS_UA.get(a["status"], a["status"])
            lines.append(
                f"▪️ *{a['event_name']}*\n"
                f"   📅 {date_str}  ⏰ {hours} год\n"
                f"   Статус: {status}"
            )
        text = "\n\n".join(lines)

    await cb.message.edit_text(text, parse_mode="Markdown",
                               reply_markup=back_menu(user["role"]))
    await cb.answer()
