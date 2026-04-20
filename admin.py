from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from config import settings
from database.db import async_session
from database.repo import UserRepo

router = Router()


class AdminStates(StatesGroup):
    waiting_user_id = State()
    waiting_days = State()


def is_admin(user_id: int) -> bool:
    return user_id in settings.ADMIN_IDS


@router.message(Command("admin"))
async def cmd_admin(message: Message):
    if not is_admin(message.from_user.id):
        return

    async with async_session() as session:
        repo = UserRepo(session)
        total = await repo.total_users()

    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="➕ Выдать подписку", callback_data="admin_give_sub")],
        [InlineKeyboardButton(text="📊 Статистика", callback_data="admin_stats")],
    ])

    await message.answer(
        f"⚙️ <b>Админ-панель</b>\n\n👥 Всего пользователей: {total}",
        reply_markup=keyboard,
        parse_mode="HTML"
    )


@router.callback_query(F.data == "admin_give_sub")
async def admin_give_sub_start(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        return
    await callback.message.answer("Введите Telegram ID пользователя:")
    await state.set_state(AdminStates.waiting_user_id)
    await callback.answer()


@router.message(AdminStates.waiting_user_id)
async def admin_get_user_id(message: Message, state: FSMContext):
    try:
        user_id = int(message.text.strip())
        await state.update_data(user_id=user_id)
        await message.answer("Введите количество дней:")
        await state.set_state(AdminStates.waiting_days)
    except ValueError:
        await message.answer("❌ Неверный ID. Попробуйте ещё раз:")


@router.message(AdminStates.waiting_days)
async def admin_get_days(message: Message, state: FSMContext):
    try:
        days = int(message.text.strip())
        data = await state.get_data()
        user_id = data["user_id"]

        async with async_session() as session:
            repo = UserRepo(session)
            user = await repo.get(user_id)
            if not user:
                await message.answer("❌ Пользователь не найден")
                await state.clear()
                return
            await repo.extend_subscription(user_id, days)

        await message.answer(f"✅ Подписка выдана пользователю {user_id} на {days} дней")
        await state.clear()

        # Notify user
        try:
            await message.bot.send_message(
                user_id,
                f"🎉 <b>Ваша подписка продлена на {days} дней!</b>\n\nСпасибо за использование нашего VPN.",
                parse_mode="HTML"
            )
        except Exception:
            pass

    except ValueError:
        await message.answer("❌ Неверное количество дней:")
