import pytest
from django.core.management import call_command

from catalog.models import Book, Category

pytestmark = [pytest.mark.unit, pytest.mark.django_db]


def test_catalog_books_fixture_loads():
    call_command("loaddata", "catalog_books", verbosity=0)

    assert Category.objects.count() == 3
    assert Book.objects.count() == 12
    assert Book.objects.filter(title="Кобзар", title_en="Kobzar").exists()
