from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo

from config import settings
from database.db import async_session
from database.repo import UserRepo

router = Router()


def get_start_keyboard() -> InlineKeyboardMarkup:
    buttons = [
        [
            InlineKeyboardButton(
                text="📱 Открыть приложение",
                web_app=WebAppInfo(url=settings.MINI_APP_URL)
            )
        ],
        [
            InlineKeyboardButton(
                text="🌐 Новостной канал",
                url=settings.NEWS_CHANNEL_URL
            )
        ],
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)


@router.message(CommandStart())
async def cmd_start(message: Message):
    # Parse referral
    referrer_id = None
    args = message.text.split()
    if len(args) > 1 and args[1].startswith("ref_"):
        try:
            referrer_id = int(args[1].replace("ref_", ""))
            if referrer_id == message.from_user.id:
                referrer_id = None
        except ValueError:
            pass

    async with async_session() as session:
        repo = UserRepo(session)
        user, is_new = await repo.get_or_create(
            telegram_id=message.from_user.id,
            username=message.from_user.username,
            full_name=message.from_user.full_name,
            referrer_id=referrer_id,
        )

        # Activate trial for new users
        if is_new and not user.is_trial_used:
            await repo.activate_trial(message.from_user.id, days=settings.TRIAL_DAYS)

    text = (
        f"🙌 <b>Первые {settings.TRIAL_DAYS} дня бесплатно для всех пользователей:</b>\n\n"
        f"1️⃣ Откройте приложение\n\n"
        f"2️⃣ Нажмите «Установка и настройка» и следуйте инструкции, "
        f"чтобы подключить VPN на своё устройство\n\n"
        f"3️⃣ Готово! Пользуйтесь VPN бесплатно {settings.TRIAL_DAYS} дня 🎉\n\n"
        f"Возникли вопросы или сложности? Нажмите <b>Поддержка</b> в приложении 🧑‍💻"
    )

    await message.answer(
        text=text,
        reply_markup=get_start_keyboard(),
        parse_mode="HTML"
    )
