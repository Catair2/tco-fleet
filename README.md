# TCO-Fleet

Учебный MVP системы расчёта полной стоимости владения автопарком (Total Cost of Ownership). Проект продолжает теоретическую работу прошлого семестра и добавляет практическую реализацию.

## Возможности

- справочник легковых автомобилей, фургонов и грузовой техники;
- журнал расходов по категориям: топливо, ТО, ремонт, шины, страхование, налоги и прочее;
- учёт пробега по датам;
- расчёт фактических расходов, амортизации, TCO и стоимости одного километра;
- прогноз расходов на следующий месяц по среднему значению трёх прошлых полных месяцев;
- сравнение автомобилей за выбранный период;
- печатная форма отчёта и выгрузка CSV;
- вход по учётной записи и разграничение прав через Django permissions;
- панель администратора Django;
- health-check для контейнеров и мониторинга.

## Технологии

Django 5.2, Python 3.12, SQLite для локальной разработки, PostgreSQL 16 в контейнерах, Nginx, Gunicorn, Docker Compose, GitHub Actions. Интерфейс сделан на Django Templates, CSS и небольшом количестве JavaScript.

## Структура проекта

```text
backend/                  серверная часть на Django
  config/                 настройки, основные URL, WSGI и ASGI
  fleet/                  модели, формы, расчёты и представления
    management/           команда создания демонстрационных данных
  manage.py               точка входа Django
  requirements.txt        основные Python-зависимости
  requirements-dev.txt    зависимости для проверок
frontend/                 интерфейс, не отдельное Node.js-приложение
  templates/              HTML-шаблоны Django
  static/                 CSS, JavaScript и favicon
scripts/
  dev.mjs                 запуск Django с поддержкой --host и --port
deploy/                   запуск в Docker
  Dockerfile              образ приложения
  compose.yaml            приложение + PostgreSQL + Nginx
  nginx/                  конфигурация reverse proxy
  .env.example            пример переменных окружения
.github/workflows/        CI pipeline
package.json              команды запуска проекта
```

За бизнес-логику отвечает `backend/fleet`, за внешний вид — `frontend`, за контейнерный запуск — `deploy`. Локальная база `backend/db.sqlite3`, собранная статика и медиафайлы не отправляются в Git.

Файл `.dockerignore` остаётся в корне проекта, потому что Docker ищет его в корне контекста сборки. Compose использует корень проекта как контекст, а Dockerfile находит по пути `deploy/Dockerfile`.

## Локальный запуск на Windows

```powershell
cd tco-fleet
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r backend/requirements.txt
python backend/manage.py migrate
python backend/manage.py seed_demo
npm run dev
```

Открыть `http://localhost:7100/`.

Или запустить напрямую через Django:

```powershell
python backend/manage.py runserver 127.0.0.1:7100
```

Демонстрационные учётные записи:

- руководитель: `demo` / `demo12345`;
- механик: `mechanic` / `mechanic12345`.

Механик может добавлять расходы и пробег, но не может добавлять автомобили. Учётные записи предназначены только для локальной демонстрации.

## Проверки

```powershell
pip install -r backend/requirements-dev.txt
ruff check .
python backend/manage.py check
```

## Запуск в Docker Compose

Требуется Docker с поддержкой Compose.

```powershell
cd deploy
Copy-Item .env.example .env
# Обязательно заменить секретный ключ и пароль БД в .env
docker compose up --build -d
docker compose exec web python manage.py seed_demo
```

Приложение будет доступно через Nginx на `http://localhost:8080/`. Состояние: `http://localhost:8080/health/`.

Остановка из папки `deploy`:

```powershell
docker compose down
```

Данные PostgreSQL и статические файлы сохраняются в именованных томах. Команда `docker compose down -v` удалит данные, поэтому для обычной остановки она не используется.

## Запуск в GitHub Codespaces

В репозитории на GitHub выбрать **Code → Codespaces → Create codespace on master**. Настройка из `.devcontainer/devcontainer.json` устанавливает Docker, собирает образ приложения и запускает Compose. Первый запуск занимает несколько минут.

После запуска контейнеров сайт можно открыть через уведомление или вкладку **Ports**, порт `8080`. Порт по умолчанию приватный, поэтому сайт доступен только владельцу Codespace.

Для добавления демонстрационных данных:

```bash
docker compose -f deploy/compose.yaml exec web python manage.py seed_demo
```

Для остановки открыть `https://github.com/codespaces`, выбрать нужный Codespace и нажать **Stop codespace**. Закрытие вкладки браузера его не останавливает. При следующем запуске Compose стартует автоматически.

## CI

Workflow `.github/workflows/ci.yml` запускается для push в `master`/`main`, pull request и вручную. Первый job устанавливает зависимости, запускает Ruff и системные проверки Django. Второй job собирает Docker-образ и временно запускает Compose с PostgreSQL, Django и Nginx. Затем проверяются health-check, страница входа и CSS. После проверки контейнеры останавливаются — сайт наружу не публикуется.

Собранный образ используется только внутри проверки и никуда не отправляется. Автоматический деплой не настроен.

## Расчёты

- **TCO за период** = фактические расходы за период + амортизация за период.
- **Амортизация** рассчитывается линейно от стоимости приобретения и срока полезного использования. Учитываются только дни внутри выбранного периода и срока владения.
- **Стоимость километра** = TCO / пробег за тот же период. Если пробег не внесён, показатель не рассчитывается.
- **Прогноз** = среднее расходов за три прошлых полных календарных месяца.

Стоимость покупки не включается в фактические расходы повторно: она учитывается через амортизацию.
