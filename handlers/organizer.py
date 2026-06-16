"""Organizer-specific callbacks."""
from aiogram import Router, F
from aiogram.types import CallbackQuery

import db
from keyboards.inline import back_menu

router = Router()


async def _require_organizer(cb: CallbackQuery) -> dict | None:
    user = await db.get_linked_user(cb.from_user.id)
    if not user:
        await cb.answer("Спочатку /link", show_alert=True)
        return None
    if user["role"] not in ("organiser", "admin") and not user.get("is_superuser"):
        await cb.answer("Цей розділ лише для організаторів.", show_alert=True)
        return None
    return user


# ── My events ─────────────────────────────────────────────────────────────────

@router.callback_query(F.data == "my_events")
async def cb_my_events(cb: CallbackQuery):
    user = await _require_organizer(cb)
    if not user:
        return

    events = await db.get_my_events(user["id"])
    if not events:
        text = "📅 У вас ще немає створених подій."
    else:
        lines = ["📅 *Мої події:*\n"]
        for e in events:
            date_str = e["date"].strftime("%d.%m.%Y") if e["date"] else "—"
            max_v = e["max_volunteers"] or "∞"
            lines.append(
                f"▪️ *{e['name']}*\n"
                f"   📅 {date_str}  ⏰ {e['hours']} год\n"
                f"   👥 {e['current_volunteers']}/{max_v} учасників\n"
                f"   ⏳ {e['pending_count']} нових  ✅ {e['approved_count']} схвалено"
            )
        text = "\n\n".join(lines)

    await cb.message.edit_text(text, parse_mode="Markdown",
                               reply_markup=back_menu(user["role"]))
    await cb.answer()


# ── Pending applicants ────────────────────────────────────────────────────────

@router.callback_query(F.data == "applicants")
async def cb_applicants(cb: CallbackQuery):
    user = await _require_organizer(cb)
    if not user:
        return

    apps = await db.get_pending_applicants(user["id"])
    if not apps:
        text = "📋 Нових заявок немає."
    else:
        lines = ["📋 *Нові заявки на ваші події:*\n"]
        for a in apps:
            date_str = a["date_requested"].strftime("%d.%m.%Y %H:%M") if a["date_requested"] else "—"
            name = a["volunteer_name"].strip() or a["volunteer_username"]
            lines.append(
                f"▪️ *{name}* (@{a['volunteer_username']})\n"
                f"   Подія: «{a['event_name']}»\n"
                f"   📅 {date_str}"
            )
        text = "\n\n".join(lines)
        text += f"\n\n_Всього нових заявок: {len(apps)}_"

    await cb.message.edit_text(text, parse_mode="Markdown",
                               reply_markup=back_menu(user["role"]))
    await cb.answer()
