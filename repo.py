from datetime import datetime, timedelta
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database.db import User, Payment


class UserRepo:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_or_create(self, telegram_id: int, username: str | None, full_name: str, referrer_id: int | None = None) -> tuple[User, bool]:
        result = await self.session.execute(select(User).where(User.telegram_id == telegram_id))
        user = result.scalar_one_or_none()
        if user:
            return user, False

        user = User(
            telegram_id=telegram_id,
            username=username,
            full_name=full_name,
            referrer_id=referrer_id,
        )
        self.session.add(user)
        await self.session.commit()
        await self.session.refresh(user)
        return user, True

    async def get(self, telegram_id: int) -> User | None:
        result = await self.session.execute(select(User).where(User.telegram_id == telegram_id))
        return result.scalar_one_or_none()

    async def activate_trial(self, telegram_id: int, days: int = 2) -> User:
        user = await self.get(telegram_id)
        user.subscription_end = datetime.now() + timedelta(days=days)
        user.is_trial_used = True
        await self.session.commit()
        return user

    async def extend_subscription(self, telegram_id: int, days: int) -> User:
        user = await self.get(telegram_id)
        base = max(user.subscription_end or datetime.now(), datetime.now())
        user.subscription_end = base + timedelta(days=days)
        await self.session.commit()
        return user

    async def set_vpn_config(self, telegram_id: int, config: str) -> None:
        user = await self.get(telegram_id)
        user.vpn_config = config
        await self.session.commit()

    async def is_subscribed(self, telegram_id: int) -> bool:
        user = await self.get(telegram_id)
        if not user or not user.subscription_end:
            return False
        return user.subscription_end > datetime.now()

    async def get_referrals_count(self, telegram_id: int) -> int:
        result = await self.session.execute(
            select(User).where(User.referrer_id == telegram_id)
        )
        return len(result.scalars().all())

    async def total_users(self) -> int:
        result = await self.session.execute(select(User))
        return len(result.scalars().all())


class PaymentRepo:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, telegram_id: int, amount: int, days: int) -> Payment:
        payment = Payment(telegram_id=telegram_id, amount=amount, days=days)
        self.session.add(payment)
        await self.session.commit()
        await self.session.refresh(payment)
        return payment

    async def confirm(self, payment_id: int, external_id: str) -> Payment:
        result = await self.session.execute(select(Payment).where(Payment.id == payment_id))
        payment = result.scalar_one()
        payment.status = "success"
        payment.payment_id = external_id
        await self.session.commit()
        return payment

    async def get_user_payments(self, telegram_id: int) -> list[Payment]:
        result = await self.session.execute(
            select(Payment).where(Payment.telegram_id == telegram_id, Payment.status == "success")
        )
        return result.scalars().all()
