from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton

from config import settings
from database.db import async_session
from database.repo import UserRepo, PaymentRepo

router = Router()


@router.message(Command("profile"))
async def cmd_profile(message: Message):
    async with async_session() as session:
        user_repo = UserRepo(session)
        payment_repo = PaymentRepo(session)

        user = await user_repo.get(message.from_user.id)
        if not user:
            await message.answer("Сначала нажмите /start")
            return

        referrals = await user_repo.get_referrals_count(message.from_user.id)
        payments = await payment_repo.get_user_payments(message.from_user.id)
        is_sub = await user_repo.is_subscribed(message.from_user.id)

    # Subscription status
    if is_sub:
        end_date = user.subscription_end.strftime("%d.%m.%Y")
        sub_status = f"✅ Активна до {end_date}"
    elif user.is_trial_used and user.subscription_end:
        sub_status = "⏰ Пробный период истёк"
    else:
        sub_status = "❌ Не активна"

    ref_link = f"https://t.me/{(await message.bot.get_me()).username}?start=ref_{message.from_user.id}"
    total_paid = sum(p.amount for p in payments)

    text = (
        f"👤 <b>Профиль</b>\n\n"
        f"🆔 ID: <code>{message.from_user.id}</code>\n"
        f"👤 Имя: {user.full_name}\n\n"
        f"📡 Подписка: {sub_status}\n\n"
        f"👥 Рефералов: {referrals}\n"
        f"💰 Всего оплачено: {total_paid} ₽\n\n"
        f"🔗 Реф. ссылка:\n<code>{ref_link}</code>"
    )

    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="💳 Купить подписку", callback_data="open_plans")],
        [InlineKeyboardButton(text="📱 Открыть приложение", web_app={"url": settings.MINI_APP_URL})],
        [InlineKeyboardButton(text="🎧 Поддержка", url="https://t.me/your_support")],
    ])

    await message.answer(text, reply_markup=keyboard, parse_mode="HTML")
