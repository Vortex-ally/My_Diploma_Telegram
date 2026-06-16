"""
/start, /link, /unlink, /menu — account linking via Django API.
"""
import aiohttp
from aiogram import Router, F
from aiogram.filters import CommandStart, Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message, CallbackQuery

import db
from config import DJANGO_API_URL
from keyboards.inline import volunteer_menu, organizer_menu, admin_menu

router = Router()


class LinkStates(StatesGroup):
    waiting_username = State()
    waiting_password = State()


# ── /start ────────────────────────────────────────────────────────────────────

@router.message(CommandStart())
async def cmd_start(msg: Message, state: FSMContext):
    await state.clear()
    user = await db.get_linked_user(msg.from_user.id)
    if user:
        await msg.answer(
            f"👋 З поверненням, *{user['first_name'] or user['username']}*!\n"
            f"Роль: *{_role_ua(user['role'])}*",
            parse_mode="Markdown",
            reply_markup=_menu_kb(user["role"]),
        )
    else:
        await msg.answer(
            "👋 Вітаю в *BoscoVolunteer Bot*!\n\n"
            "Щоб отримувати сповіщення, прив'яжіть свій акаунт — "
            "введіть /link",
            parse_mode="Markdown",
        )


# ── /link ─────────────────────────────────────────────────────────────────────

@router.message(Command("link"))
async def cmd_link(msg: Message, state: FSMContext):
    await state.set_state(LinkStates.waiting_username)
    await msg.answer("Введіть ваш *логін або email* на сайті BoscoVolunteer:", parse_mode="Markdown")


@router.message(LinkStates.waiting_username)
async def link_got_username(msg: Message, state: FSMContext):
    await state.update_data(username=msg.text.strip())
    await state.set_state(LinkStates.waiting_password)
    await msg.answer("Тепер введіть *пароль*:", parse_mode="Markdown")


@router.message(LinkStates.waiting_password)
async def link_got_password(msg: Message, state: FSMContext):
    data = await state.get_data()
    username = data["username"]
    password = msg.text.strip()
    await state.clear()

    # Delete the password message for safety
    try:
        await msg.delete()
    except Exception:
        pass

    wait = await msg.answer("🔄 Перевіряємо дані…")

    async with aiohttp.ClientSession() as session:
        try:
            resp = await session.post(
                f"{DJANGO_API_URL}/api/auth/login/",
                json={"email": username, "password": password},
                timeout=aiohttp.ClientTimeout(total=10),
            )
            if resp.status == 200:
                body = await resp.json()
                user_data = body.get("user", {})
                user_id = user_data.get("id")
                role = user_data.get("role", "volunteer")
                name = user_data.get("first_name") or user_data.get("username", "")

                ok = await db.link_telegram(msg.from_user.id, user_id)
                if ok:
                    await wait.edit_text(
                        f"✅ Акаунт *{name}* прив'язано!\n"
                        f"Роль: *{_role_ua(role)}*\n\n"
                        "Тепер ви будете отримувати сповіщення 🔔",
                        parse_mode="Markdown",
                        reply_markup=_menu_kb(role),
                    )
                else:
                    await wait.edit_text("⚠️ Помилка збереження. Спробуйте /link ще раз.")
            else:
                await wait.edit_text("❌ Невірний логін або пароль. Спробуйте /link знову.")
        except aiohttp.ClientConnectorError:
            await wait.edit_text("⚠️ Не вдалось підключитись до сервера. Перевірте, чи запущено Django.")
        except Exception as e:
            await wait.edit_text(f"⚠️ Помилка: {e}")


# ── /unlink ───────────────────────────────────────────────────────────────────

@router.message(Command("unlink"))
async def cmd_unlink(msg: Message):
    await db.unlink_telegram(msg.from_user.id)
    await msg.answer("🔓 Акаунт відв'язано. Сповіщення зупинено.")


# ── /menu ─────────────────────────────────────────────────────────────────────

@router.message(Command("menu"))
async def cmd_menu(msg: Message):
    user = await db.get_linked_user(msg.from_user.id)
    if not user:
        await msg.answer("❗ Спочатку прив'яжіть акаунт — /link")
        return
    await msg.answer("Головне меню:", reply_markup=_menu_kb(user["role"]))


# ── Menu callbacks from back buttons ─────────────────────────────────────────

@router.callback_query(F.data.in_({"menu_volunteer", "menu_organizer", "menu_admin"}))
async def cb_back_to_menu(cb: CallbackQuery):
    user = await db.get_linked_user(cb.from_user.id)
    if not user:
        await cb.answer("Спочатку /link")
        return
    await cb.message.edit_text("Головне меню:", reply_markup=_menu_kb(user["role"]))
    await cb.answer()


# ── Profile ───────────────────────────────────────────────────────────────────

@router.callback_query(F.data == "profile")
async def cb_profile(cb: CallbackQuery):
    user = await db.get_linked_user(cb.from_user.id)
    if not user:
        await cb.answer("Спочатку /link", show_alert=True)
        return
    name = f"{user['first_name']} {user['last_name']}".strip() or user["username"]
    text = (
        f"👤 *{name}*\n"
        f"🔑 Логін: `{user['username']}`\n"
        f"📧 Email: `{user['email']}`\n"
        f"🏷 Роль: *{_role_ua(user['role'])}*"
    )
    await cb.message.edit_text(text, parse_mode="Markdown",
                               reply_markup=back_kb(user["role"]))
    await cb.answer()


# ── Helpers ───────────────────────────────────────────────────────────────────

def _role_ua(role: str) -> str:
    return {"volunteer": "Волонтер", "organiser": "Організатор", "admin": "Адміністратор"}.get(role, role)


def _menu_kb(role: str):
    if role == "organiser":
        return organizer_menu()
    if role == "admin":
        return admin_menu()
    return volunteer_menu()


def back_kb(role: str):
    from keyboards.inline import back_menu
    return back_menu(role)
