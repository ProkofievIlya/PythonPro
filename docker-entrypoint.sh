#!/bin/sh
set -e
python manage.py migrate --noinput
python manage.py collectstatic --noinput
# Порожня база (новий деплой) - завантажуємо каталог: 3 категорії і 12 книг.
if python manage.py shell -c "from catalog.models import Book; raise SystemExit(0 if Book.objects.exists() else 1)"; then
  echo "Каталог уже заповнено."
else
  python manage.py loaddata catalog_books
fi
exec "$@"
