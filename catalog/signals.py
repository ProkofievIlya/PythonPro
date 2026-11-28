"""Інвалідація кешу каталогу при зміні книг і категорій."""

from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from .cache import bump_catalog_version, invalidate_book
from .models import Book, Category


@receiver([post_save, post_delete], sender=Book)
def book_changed(sender, instance: Book, **kwargs) -> None:
    invalidate_book(instance.pk)


@receiver([post_save, post_delete], sender=Category)
def category_changed(sender, instance: Category, **kwargs) -> None:
    for pk in instance.books.values_list("pk", flat=True) if instance.pk else []:
        invalidate_book(pk)
    bump_catalog_version()
