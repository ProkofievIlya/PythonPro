"""Кешування каталогу: low-level кеш книги, версійований кеш сторінок, ключі фрагментів."""

from functools import wraps

from django.conf import settings
from django.core.cache import cache
from django.core.cache.utils import make_template_fragment_key
from django.views.decorators.cache import cache_page

from .cart import SESSION_KEY as CART_SESSION_KEY
from .models import Book

BOOK_CACHE_TIMEOUT: int = getattr(settings, "BOOK_CACHE_TIMEOUT", 60 * 15)
PAGE_CACHE_TIMEOUT: int = getattr(settings, "PAGE_CACHE_TIMEOUT", 60 * 5)
CATALOG_VERSION_KEY = "catalog:version"


def book_cache_key(pk: int) -> str:
    return f"catalog:book:{pk}"


def get_book_cached(pk: int) -> Book | None:
    """Книга з категорією з Redis; при промаху - один запит у БД."""
    return cache.get_or_set(
        book_cache_key(pk),
        lambda: Book.objects.select_related("category").filter(pk=pk).first(),
        BOOK_CACHE_TIMEOUT,
    )


def catalog_version() -> int:
    return cache.get_or_set(CATALOG_VERSION_KEY, 1, None)


def bump_catalog_version() -> None:
    """Нова версія -> усі закешовані сторінки каталогу стають неактуальними."""
    try:
        cache.incr(CATALOG_VERSION_KEY)
    except ValueError:
        cache.set(CATALOG_VERSION_KEY, 2, None)


def catalog_cache_page(timeout: int = PAGE_CACHE_TIMEOUT):
    """cache_page з префіксом-версією: інвалідація без перебору ключів.

    Кешуються лише сторінки для анонімів з порожнім кошиком: у шапці є лічильник
    кошика та ім'я користувача, які не можна віддавати з чужого кешу.
    """

    def decorator(view):
        @wraps(view)
        def wrapper(request, *args, **kwargs):
            if request.user.is_authenticated or request.session.get(CART_SESSION_KEY):
                return view(request, *args, **kwargs)
            prefix = f"catalog:v{catalog_version()}"
            return cache_page(timeout, key_prefix=prefix)(view)(request, *args, **kwargs)

        return wrapper

    return decorator


def invalidate_book(pk: int) -> None:
    """Скидає low-level кеш книги, її фрагменти (усі мови) і сторінки каталогу."""
    keys = [book_cache_key(pk)]
    keys += [make_template_fragment_key("book_detail", [pk, code]) for code, _ in settings.LANGUAGES]
    cache.delete_many(keys)
    bump_catalog_version()
