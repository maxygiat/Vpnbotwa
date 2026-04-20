from aiogram import Router, F
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton, Message
from aiogram.filters import Command

from database.db import async_session
from database.repo import UserRepo, PaymentRepo

router = Router()

PLANS = {
    "1m": {"days": 30, "price": 299, "label": "1 месяц — 299 ₽"},
    "3m": {"days": 90, "price": 699, "label": "3 месяца — 699 ₽ 🔥"},
    "6m": {"days": 180, "price": 1199, "label": "6 месяцев — 1199 ₽"},
    "1y": {"days": 365, "price": 1999, "label": "1 год — 1999 ₽ 💎"},
}


def plans_keyboard() -> InlineKeyboardMarkup:
    buttons = [
        [InlineKeyboardButton(text=plan["label"], callback_data=f"buy_{key}")]
        for key, plan in PLANS.items()
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)


@router.message(Command("subscription"))
async def cmd_subscription(message: Message):
    async with async_session() as session:
        repo = UserRepo(session)
        is_sub = await repo.is_subscribed(message.from_user.id)
        user = await repo.get(message.from_user.id)

    if is_sub:
        end_date = user.subscription_end.strftime("%d.%m.%Y")
        text = f"✅ <b>Ваша подписка активна до {end_date}</b>\n\nПродлить подписку:"
    else:
        text = "❌ <b>Подписка не активна</b>\n\nВыберите тариф:"

    await message.answer(text, reply_markup=plans_keyboard(), parse_mode="HTML")


@router.callback_query(F.data.startswith("buy_"))
async def process_buy(callback: CallbackQuery):
    plan_key = callback.data.replace("buy_", "")
    plan = PLANS.get(plan_key)

    if not plan:
        await callback.answer("Тариф не найден", show_alert=True)
        return

    async with async_session() as session:
        payment_repo = PaymentRepo(session)
        payment = await payment_repo.create(
            telegram_id=callback.from_user.id,
            amount=plan["price"],
            days=plan["days"],
        )

    # TODO: Integrate real payment (Telegram Stars / YooMoney / Cryptomus)
    # For now — simulate success
    await callback.message.edit_text(
        f"💳 <b>Оплата</b>\n\n"
        f"Тариф: {plan['label']}\n"
        f"Сумма: {plan['price']} ₽\n\n"
        f"🔧 Платёжная система в разработке.\n"
        f"Напишите в поддержку для ручной активации.",
        parse_mode="HTML"
    )
    await callback.answer()
