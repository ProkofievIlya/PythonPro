"""Lesson31: Redis-кеш каталогу, інвалідація через signals і задачі Celery."""

from datetime import timedelta
from decimal import Decimal
from pathlib import Path

import pytest
from django.conf import settings
from django.contrib.sessions.models import Session
from django.core import mail
from django.core.cache import cache
from django.core.cache.utils import make_template_fragment_key
from django.urls import reverse
from django.utils import timezone

from catalog import tasks
from catalog.cache import book_cache_key, catalog_version, get_book_cached
from catalog.models import Order
from tests.factories import BookFactory, OrderFactory, OrderItemFactory

pytestmark = pytest.mark.django_db


class TestLowLevelCache:
    def test_book_is_cached_and_second_read_hits_no_db(self, django_assert_num_queries):
        book = BookFactory()
        get_book_cached(book.pk)
        with django_assert_num_queries(0):
            assert get_book_cached(book.pk).pk == book.pk

    def test_save_invalidates_book_cache(self):
        book = BookFactory(price=Decimal("10.00"))
        get_book_cached(book.pk)
        book.price = Decimal("99.00")
        book.save()
        assert cache.get(book_cache_key(book.pk)) is None
        assert get_book_cached(book.pk).price == Decimal("99.00")

    def test_delete_invalidates_book_cache(self):
        book = BookFactory()
        pk = book.pk
        get_book_cached(pk)
        book.delete()
        assert get_book_cached(pk) is None

    def test_category_change_invalidates_its_books(self):
        book = BookFactory()
        get_book_cached(book.pk)
        book.category.name = "Нова назва"
        book.category.save()
        assert cache.get(book_cache_key(book.pk)) is None

    def test_detail_view_returns_404_for_missing_book(self, client):
        assert client.get(reverse("catalog:book_detail", args=[999999])).status_code == 404


class TestFragmentAndViewCache:
    def test_detail_fragment_cached_and_dropped_on_save(self, client):
        book = BookFactory()
        client.get(reverse("catalog:book_detail", args=[book.pk]))
        key = make_template_fragment_key("book_detail", [book.pk, "uk"])
        assert cache.get(key) is not None
        book.save()
        assert cache.get(key) is None

    def test_book_save_bumps_catalog_version(self):
        before = catalog_version()
        BookFactory()
        assert catalog_version() > before

    def test_list_page_shows_new_book_after_invalidation(self, client):
        url = reverse("catalog:book_list")
        client.get(url)
        BookFactory(title="Свіжа книга")
        assert "Свіжа книга" in client.get(url).content.decode()

    def test_page_not_cached_for_authenticated_user(self, auth_client):
        url = reverse("catalog:home")
        auth_client.get(url)
        assert not any(k for k in cache._cache if "views.decorators.cache" in k)


class TestTasks:
    def test_send_order_email_task(self):
        item = OrderItemFactory(order__email="buyer@example.com")
        tasks.send_order_email_task.delay(item.order_id)
        assert len(mail.outbox) == 1
        assert mail.outbox[0].to == ["buyer@example.com"]

    def test_generate_sales_report_writes_csv(self, tmp_path, settings):
        settings.MEDIA_ROOT = tmp_path
        item = OrderItemFactory(order__status=Order.Status.PAID, quantity=2, price=Decimal("50.00"))
        OrderItemFactory(order__status=Order.Status.PENDING)
        path = Path(tasks.generate_sales_report.delay(1).get())
        rows = path.read_text(encoding="utf-8").splitlines()
        assert rows[0] == "book_id,title,quantity,revenue,orders"
        assert len(rows) == 2
        assert rows[1].startswith(f"{item.book_id},")
        assert ",2,100.00,1" in rows[1]

    def test_clear_expired_sessions(self):
        Session.objects.create(
            session_key="old", session_data="", expire_date=timezone.now() - timedelta(days=1)
        )
        Session.objects.create(
            session_key="fresh", session_data="", expire_date=timezone.now() + timedelta(days=1)
        )
        tasks.clear_expired_sessions.delay()
        assert list(Session.objects.values_list("session_key", flat=True)) == ["fresh"]

    def test_cancel_stale_orders_task(self):
        order = OrderFactory()
        Order.objects.filter(pk=order.pk).update(created_at=timezone.now() - timedelta(hours=30))
        assert tasks.cancel_stale_orders_task.delay(24).get() == 1

    def test_beat_schedule_has_periodic_tasks(self):
        names = {entry["task"] for entry in settings.CELERY_BEAT_SCHEDULE.values()}
        assert names == {
            "catalog.tasks.clear_expired_sessions",
            "catalog.tasks.cancel_stale_orders_task",
            "catalog.tasks.generate_sales_report",
        }
