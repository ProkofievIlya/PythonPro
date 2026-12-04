# Bookstore

[![Django CI](https://github.com/ProkofievIlya/PythonPro/actions/workflows/django.yml/badge.svg?branch=Lesson33)](https://github.com/ProkofievIlya/PythonPro/actions/workflows/django.yml)
[![codecov](https://codecov.io/gh/ProkofievIlya/PythonPro/branch/Lesson33/graph/badge.svg)](https://codecov.io/gh/ProkofievIlya/PythonPro)

Навчальний каталог книг на Django: список і картка книги, додавання та редагування, вхід користувачів і права доступу.

## Можливості

- Категорії та книги, адмінка
- Сторінки каталогу на Bootstrap: список, деталі, форма, видалення
- Пошук, фільтр за категорією та наявністю, пагінація по 4 книги
- Свій користувач (`CustomUser`, поле `phone`)
- Реєстрація, вхід і вихід. Кнопка GitHub з’являється, якщо в `.env` задані ключі
- Групи «Менеджери каталогу» та «Переглядачі»
- Додавати, змінювати і видаляти книги можуть лише користувачі з відповідним правом
- Django Debug Toolbar (коли `DEBUG=True`)
- Лог запитів у консоль і файл `logs/django.log`
- Кошик у сесії, замовлення і оплата Stripe Checkout
- Лист на email після створення замовлення (у розробці друкується в консоль контейнера)

## Вимоги

- Python 3.10+
- pip

## Запуск у Docker

Потрібні Docker і Docker Compose. У `.env` уже мають бути змінні PostgreSQL і Redis (зразок у `.env.example`).

```powershell
docker compose up --build
```

Сайт: http://127.0.0.1:8001/

Контейнер `web` сам виконує `migrate` і `collectstatic`. Дані PostgreSQL лежать у volume `postgres_data`, зібрана статика — у `static_data`.

## Запуск без Docker

PostgreSQL і Redis мають уже працювати. У `.env` поставте `POSTGRES_HOST=localhost` і `REDIS_URL=redis://127.0.0.1:6379/1`.

```powershell
cd "шлях\до\Django_Lesson"
pip install -r requirements.txt
copy .env.example .env
python manage.py migrate
python manage.py createsuperuser
python manage.py seed_demo
python manage.py runserver
```

У `.env` задайте `DJANGO_SECRET_KEY`. Якщо в ключі є `#` або `$`, візьміть значення в лапки.

- Сайт: http://127.0.0.1:8000/
- Вхід: http://127.0.0.1:8000/accounts/login/
- Реєстрація: http://127.0.0.1:8000/accounts/signup/
- Адмінка: http://127.0.0.1:8000/admin/

Суперкористувач бачить усі дії з книгами. Звичайного користувача після реєстрації треба додати в групу в адмінці, інакше він може лише переглядати каталог.

### Швидкий запуск без Docker (SQLite)

```powershell
$env:DJANGO_SETTINGS_MODULE = "bookstore.settings.local"
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

`bookstore/settings/local.py` використовує файл `db_local.sqlite3` і кеш у пам'яті, тож PostgreSQL і Redis не потрібні.

## Структура

```
bookstore/          налаштування, логування, middleware
accounts/           користувач, групи
catalog/            моделі, сторінки каталогу, форми
templates/          вхід, реєстрація, сторінки 403, 404, 500
static/             свої стилі
```

## Змінні оточення

| Змінна | Опис |
|--------|------|
| `DJANGO_SECRET_KEY` | Секретний ключ |
| `DJANGO_DEBUG` | `True` або `False` |
| `DJANGO_ALLOWED_HOSTS` | Хости через кому |
| `GITHUB_CLIENT_ID` | Необов’язково, для кнопки GitHub |
| `GITHUB_CLIENT_SECRET` | Необов’язково, для кнопки GitHub |

Пароль у `.env` не зберігається. Файл `.env` у git не потрапляє.

Для GitHub OAuth callback: `http://127.0.0.1:8000/accounts/github/login/callback/`

## Демо-дані

```powershell
python manage.py seed_demo
```

Команда додає 3 категорії та кілька книг, якщо їх ще немає.

## Інтернаціоналізація (uk + en)

- Мови: українська (за замовчуванням) і англійська, перемикач `UK / EN` у навбарі (`/i18n/setlang/`, мова зберігається в cookie `django_language`; також враховується `Accept-Language`).
- Вихідні рядки (msgid) — українські; переклади лежать у `locale/<мова>/LC_MESSAGES/django.po`, скомпільовані файли `django.mo` вже в репозиторії.
- Дані книг і категорій мають англійські поля (`title_en`, `author_en`, `description_en`, `name_en`): у англійському інтерфейсі показуються вони, а якщо поле порожнє — українське значення. Заповнюються в адмінці (блок «Англійською») або формі книги; `seed_demo` додає переклади демо-книг.
- Перекладено: verbose_name моделей і статуси замовлення, форми та їхні помилки, шаблони (`{% trans %}`, `{% blocktrans %}` з множиною), повідомлення `messages`, лист із замовленням, JSON-помилки API.
- Оновити переклади після зміни текстів (потрібен GNU gettext):

```powershell
python manage.py makemessages -l uk -l en
python manage.py compilemessages
```

- Без gettext (наприклад, на Windows) `.mo` можна зібрати зі `.po` скриптом: `python scripts/compile_messages.py`.

## Async-в'ю (async ORM)

| URL | Опис |
|-----|------|
| `/api/stats/` | кількість книг/категорій, залишок, середня ціна (`acount`, `aaggregate`, `asyncio.gather`) |
| `/api/books/?q=&category=&in_stock=1` | пошук книг (`async for` по QuerySet) |
| `/api/categories/<slug>/` | категорія з книгами (`aget`) |
| `/api/orders/` | замовлення поточного користувача (`await request.auser()`) |

## Кешування, Celery, NGINX, Sentry (Lesson31)

Сервіси `docker compose up --build`: `db`, `redis`, `web` (Gunicorn), `celery`, `celery-beat`, `nginx`.
Сайт відкривається через NGINX: http://127.0.0.1:8001/ (статика `/static/` і `/media/` віддаються NGINX).

**Кеш (Redis, `catalog/cache.py`):**
- view cache - головна і каталог (`catalog_cache_page`, лише для анонімів з порожнім кошиком);
- template fragment - блок опису книги в `book_detail.html` (`{% cache %}`, окремо для кожної мови);
- low-level - об'єкт книги з категорією (`get_book_cached`).

Інвалідація - `catalog/signals.py`: `post_save`/`post_delete` для `Book` і `Category` скидають кеш книги,
її фрагменти і збільшують версію кешу сторінок.

**Celery (`bookstore/celery.py`, `catalog/tasks.py`):** брокер Redis db 0, результати db 2.
Задачі: `send_order_email_task` (лист після оплати, з повторами), `generate_sales_report` (CSV у `media/reports/`),
`clear_expired_sessions`, `cancel_stale_orders_task`. Розклад Celery Beat - `CELERY_BEAT_SCHEDULE` у settings
(сесії - щодня о 03:00, старі замовлення - щогодини, звіт - щодня о 00:05).

```bash
docker compose logs -f celery celery-beat
docker compose exec web python manage.py shell -c "from catalog.tasks import generate_sales_report; print(generate_sales_report.delay(7).get())"
```

**Sentry:** задайте `SENTRY_DSN` у `.env` - помилки Django і Celery надсилатимуться в Sentry.

## CI/CD і деплой (Lesson33)

### Налаштування за середовищами

| Модуль | Для чого |
|---|---|
| `bookstore/settings/base.py` | спільні налаштування |
| `bookstore/settings/development.py` | розробка: `DEBUG=True`, Debug Toolbar (за замовчуванням) |
| `bookstore/settings/production.py` | прод: `DEBUG=False`, HTTPS, HSTS, secure cookies, `DATABASE_URL`, `REDIS_URL`, WhiteNoise |
| `bookstore/settings/test.py` | pytest: SQLite у пам'яті, locmem-кеш |
| `bookstore/settings/local.py` | запуск без Docker на SQLite |

Модуль обирається змінною `DJANGO_SETTINGS_MODULE`. Усі секрети - тільки зі змінних оточення (`.env` локально, панель хостингу в проді).

### GitHub Actions (`.github/workflows/django.yml`)

1. **lint** - `black --check` і `flake8`.
2. **test** - `pytest` з coverage (поріг 70%), звіт у Codecov, `manage.py check --deploy` з production-налаштуваннями.
3. **docker** - збірка образу і push у Docker Hub (`<user>/bookstore:latest` і `:<sha>`).

Секрети репозиторію (Settings -> Secrets and variables -> Actions): `DOCKERHUB_USERNAME`, `DOCKERHUB_TOKEN`, `CODECOV_TOKEN`.

Перед комітом локально:

```powershell
pip install -r requirements-dev.txt
black .
flake8
pytest
```

### Деплой на Render

`render.yaml` (Blueprint) створює web-сервіс із Dockerfile, PostgreSQL і Redis (Key Value). Gunicorn слухає `$PORT`, статику віддає WhiteNoise, міграції і `collectstatic` виконує `docker-entrypoint.sh`.

1. render.com -> New -> Blueprint -> обрати репозиторій і гілку `Lesson33`.
2. Render сам створить базу, Redis і `DJANGO_SECRET_KEY`; домен додається в `ALLOWED_HOSTS` автоматично (`RENDER_EXTERNAL_HOSTNAME`).
3. Health check: `GET /health/` -> `{"status": "ok", "database": "ok", "cache": "ok"}` (503, якщо БД або Redis недоступні).

На безкоштовному плані окремого Celery worker немає, тому `CELERY_TASK_ALWAYS_EAGER=true` - задачі виконуються одразу у веб-процесі.

## Тести

```powershell
pip install -r requirements-dev.txt
pytest
```

- `pytest-django` + `factory-boy` (`tests/factories.py`), налаштування `bookstore/settings/test.py` (SQLite у пам'яті, locmem-кеш і пошта — Postgres та Redis не потрібні).
- `tests/unit/` — моделі, форми, в'ю, корзина, сервіси оформлення, async API, i18n; `tests/integration/` — наскрізні сценарії користувача.
- Stripe і email замінені mock-ами (`unittest.mock`, `mailoutbox`), реальні запити не виконуються.
- Покриття: `pytest` одразу показує звіт `--cov`; поріг 70% задано в `.coveragerc` (`fail_under`). Окремі групи: `pytest -m unit`, `pytest -m integration`.

## Оплата Stripe: як це працює

- Після створення замовлення книги резервуються (зменшується залишок), користувача переводить на Stripe Checkout.
- Сторінка `/checkout/success/` **перепитує Stripe** (`Session.retrieve`) і позначає замовлення оплаченим лише при `payment_status == "paid"` і тільки для власника замовлення. Лист із замовленням надсилається після оплати.
- Webhook `/stripe/webhook/` приймає події **лише з перевіреним підписом**: без `STRIPE_WEBHOOK_SECRET` він відповідає 400. Обробляються `checkout.session.completed` / `async_payment_succeeded` (оплачено) та `checkout.session.expired` / `async_payment_failed` (замовлення скасовується, книги повертаються на склад).
- Локально секрет webhook дає Stripe CLI: `stripe listen --forward-to 127.0.0.1:8000/stripe/webhook/` (виведений `whsec_...` вписати в `.env`).
- Неоплачені замовлення, яким більше доби, можна скасувати вручну: `python manage.py cancel_stale_orders --hours 24`.

## AI Usage

У Lesson25 AI використано для покращення проєкту:

- **Code review** трьох складних в'ю (`checkout`, `checkout_success`, `stripe_webhook`): оригінал, рекомендації та фінальний код у [`AI_REVIEW.md`](AI_REVIEW.md).
- **Тести моделей**: `tests/unit/test_models_ai.py` (кожен тест має коментар `Generated with AI, reviewed and modified`) і `tests/unit/test_review_fixes.py` (тести правок після ревʼю).
- **Документація**: docstrings для всіх в'ю в `catalog/views.py` та `accounts/views.py`, цей розділ README.
- **Промпти**, які використовувались (повний текст у [`AI_PROMPTS.md`](AI_PROMPTS.md)):
  1. Code review в'ю `checkout`, `checkout_success`, `stripe_webhook`: безпека, обробка помилок, логування, без зміни поведінки.
  2. Оцінка кожної рекомендації: чи валідна саме для цього проєкту.
  3. Тести моделей `Category`, `Book`, `Order`, `OrderItem` на граничні випадки через factory-boy, без дублів, з коментарем `Generated with AI, reviewed and modified`.
  4. Тести правок після ревʼю (логування, вебхук без id, невідоме замовлення), Stripe через mock.
  5. Українські docstrings для всіх в'ю без зміни коду.
  6. Оновлення README: розділ AI Usage та команди для coverage.

Coverage-звіт для моделей:

```powershell
# покриття моделей (рядок catalog/models.py у таблиці, потрібно >= 60%)
pytest tests/unit/test_models.py tests/unit/test_models_ai.py --cov-report=term-missing --cov-fail-under=0
# повний прогін і HTML-звіт: htmlcov/index.html (загальний поріг 70%)
pytest --cov-report=html
```
