"""اسکریپت‌های CLI: python -m app.cli <command>"""

import sys

from sqlalchemy import select

from app.core.config import settings
from app.core.database import Base, SessionLocal, engine
from app.core.security import hash_password
from app.models import Category, Product, Store, User, UserRole
from app.models.discount import DiscountStatus, VerificationStatus


def init_db() -> None:
    import app.models  # noqa: F401  — ثبت همه مدل‌ها

    Base.metadata.create_all(bind=engine)
    print("database tables created")

    db = SessionLocal()
    try:
        admin = db.execute(
            select(User).where(User.username == settings.admin_username)
        ).scalar_one_or_none()
        if admin is None:
            db.add(
                User(
                    username=settings.admin_username,
                    password_hash=hash_password(settings.admin_initial_password),
                    full_name="مدیر سامانه",
                    role=UserRole.ADMIN,
                )
            )
            db.commit()
            print(f"admin user created: {settings.admin_username}")
        else:
            print("admin user already exists")
    finally:
        db.close()


def seed_demo() -> None:
    """داده آزمایشیِ برچسب‌دار برای توسعه و تست (نه اطلاعات واقعی)."""
    from app.models import Discount, DiscountSource, SourceType

    init_db()
    db = SessionLocal()
    try:
        if db.execute(select(Store).limit(1)).scalar_one_or_none() is not None:
            print("seed skipped: data already exists")
            return

        demo_store = Store(
            name="فروشگاه آزمایشی دمو",
            slug="demo",
            description="فروشگاه ساختگی فقط برای نمایش و تست رابط کاربری — داده واقعی نیست",
            address="ساری، خیابان نمونه",
            is_active=True,
        )
        db.add(demo_store)
        db.flush()

        from app.models import Branch

        db.add(
            Branch(
                store_id=demo_store.id,
                name="شعبه مرکزی (آزمایشی)",
                address="ساری، خیابان نمونه، پلاک ۱",
                lat=36.5655,  # مختصات آزمایشی (نزدیک مرکز ساری)
                lng=53.0589,
                is_active=True,
            )
        )

        for name, slug in [
            ("خواربار و مواد غذایی", "grocery"),
            ("نوشیدنی", "beverages"),
            ("شوینده و بهداشتی", "cleaning"),
        ]:
            db.add(Category(name=name, slug=slug))

        db.flush()

        products = [
            Product(name="برنج طارم", brand="نمونه", unit="kg", weight=10),
            Product(name="روغن آفتابگردان", brand="نمونه", unit="l", volume=1.5),
            Product(name="ماشین لباسشویی مایع", brand="نمونه", unit="l", volume=2),
        ]
        db.add_all(products)
        db.flush()

        db.add(
            DiscountSource(
                store_id=demo_store.id,
                name="منبع دمو (داده آزمایشی)",
                source_type=SourceType.MANUAL,
                connector_key="demo",
                is_active=False,
                interval_minutes=360,
            )
        )

        db.add(
            Discount(
                name="[آزمایشی] برنج طارم — ۲۰ درصد",
                product_id=products[0].id,
                store_id=demo_store.id,
                old_price=1_200_000,
                new_price=960_000,
                discount_percent=20,
                status=DiscountStatus.ACTIVE,
                verification=VerificationStatus.VERIFIED,
                raw_data='{"test_data": true}',
            )
        )
        db.commit()
        print("demo seed data created (labelled test data)")
    finally:
        db.close()


def seed_price_history() -> None:
    """داده آزمایشی برچسب‌دار: ۳۰ روز تاریخچه قیمت برای نمودار (نه اطلاعات واقعی)."""
    import random
    from datetime import datetime, timedelta, timezone

    from app.models.discount import PriceRecord, VerificationStatus
    from app.models.store import Store

    init_db()
    db = SessionLocal()
    try:
        products = db.query(Product).filter(Product.is_active.is_(True)).all()
        stores = db.query(Store).filter(Store.is_active.is_(True)).all()
        if not products or not stores:
            print("seed-price-history skipped: no products/stores")
            return
        existing = db.query(PriceRecord).filter(PriceRecord.source == "demo-seed").count()
        if existing:
            print(f"seed-price-history skipped: {existing} demo records already exist")
            return

        rng = random.Random(42)
        now = datetime.now(timezone.utc)
        added = 0
        for product in products:
            base = 1_000_000
            for store in stores[:2]:
                price = float(base * rng.uniform(0.9, 1.1))
                for days_ago in range(30, -1, -1):
                    # تغییرات کوچک روزانه + یک «تخفیف» اخیر برای بعضی ترکیب‌ها
                    price *= rng.uniform(0.985, 1.015)
                    if days_ago <= 7 and product.id % 2 == store.id % 2:
                        price *= 0.9  # افت اخیر قیمت (آزمایشی)
                    recorded = now - timedelta(days=days_ago)
                    db.add(
                        PriceRecord(
                            product_id=product.id,
                            store_id=store.id,
                            price=round(price, -3),
                            recorded_at=recorded,
                            source="demo-seed",
                            verification=VerificationStatus.VERIFIED,
                        )
                    )
                    added += 1
        db.commit()
        print(f"seed-price-history: {added} test price records added (labelled demo-seed)")
    finally:
        db.close()


def main() -> None:
    commands = {"init-db": init_db, "seed-demo": seed_demo, "seed-price-history": seed_price_history}
    if len(sys.argv) < 2 or sys.argv[1] not in commands:
        print("usage: python -m app.cli [init-db|seed-demo|seed-price-history]")
        sys.exit(1)
    commands[sys.argv[1]]()


if __name__ == "__main__":
    main()
