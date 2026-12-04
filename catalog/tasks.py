"""Фонові задачі Celery: листи, звіти, очищення сесій і старих замовлень."""

import csv
from decimal import Decimal
import logging
from datetime import timedelta
from pathlib import Path

from celery import shared_task
from django.conf import settings
from django.core.management import call_command
from django.db.models import Count, DecimalField, F, Sum
from django.utils import timezone

from . import checkout
from .models import Order, OrderItem

logger = logging.getLogger("bookstore")


@shared_task(bind=True, autoretry_for=(Exception,), retry_backoff=True, max_retries=3)
def send_order_email_task(self, order_id: int) -> None:
    """Лист із підсумком замовлення; при збої SMTP - до трьох повторів."""
    checkout.send_order_email(order_id)


@shared_task
def generate_sales_report(days: int = 1) -> str:
    """CSV-звіт продажів (оплачені замовлення за N днів) у MEDIA_ROOT/reports; повертає шлях."""
    since = timezone.now() - timedelta(days=days)
    rows = (
        OrderItem.objects.filter(order__status=Order.Status.PAID, order__created_at__gte=since)
        .values("book_id", "book__title")
        .annotate(
            total_quantity=Sum("quantity"),
            revenue=Sum(F("price") * F("quantity"), output_field=DecimalField(max_digits=12, decimal_places=2)),
            orders=Count("order", distinct=True),
        )
        .order_by("-revenue")
    )
    reports_dir = Path(settings.MEDIA_ROOT) / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)
    path = reports_dir / f"sales_{timezone.localdate():%Y-%m-%d}_{days}d.csv"
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["book_id", "title", "quantity", "revenue", "orders"])
        for row in rows:
            # SQLite повертає 100 замість 100.00 - форматуємо суму явно.
            revenue = f"{Decimal(row['revenue']):.2f}"
            writer.writerow([row["book_id"], row["book__title"], row["total_quantity"], revenue, row["orders"]])
    logger.info("Звіт продажів збережено: %s", path)
    return str(path)


@shared_task
def clear_expired_sessions() -> None:
    """Видаляє прострочені сесії з БД (те саме, що manage.py clearsessions)."""
    call_command("clearsessions")


@shared_task
def cancel_stale_orders_task(hours: int = 24) -> int:
    """Скасовує неоплачені замовлення, старші за N годин."""
    return checkout.cancel_stale_orders(timedelta(hours=hours))
