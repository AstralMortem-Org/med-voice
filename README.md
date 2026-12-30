# Проєкт: MedVoice

Хмарна система для клінік. Кожна клініка має власну адресу, наприклад `clinic.med-voice.com`, та ізольоване сховище: окрему схему бази даних і окрему теку аудіозаписів. Клініки додає оператор у панелі керування `admin.med-voice.com`; відкритої реєстрації немає. Працювати можна у браузері або в десктопному додатку ([Tauri](https://tauri.app/)). Сервер ([FastAPI](https://fastapi.tiangolo.com/), Docker Compose) розпізнає мовлення та створює підсумки.

## 🚀 Сервер

Потрібні [Docker](https://docs.docker.com/engine/install/) з Compose, 16 ГБ пам'яті (без Langfuse — 8 ГБ), відкриті порти 80 і 443 та два DNS-записи типу A: для домену (`med-voice.com`) і для всіх піддоменів (`*.med-voice.com`).

```bash
./setup-env.sh med-voice.com          # створює .env з випадковими ключами
docker compose up -d --build
docker compose run --rm backend create-operator you@example.com   # доступ до панелі; повторний запуск змінює пароль
```

**Збережіть `BACKUP_PASSWORD` і `DATA_ENCRYPTION_KEY` з `.env` поза сервером.** Без них неможливо відкрити резервні копії та аудіозаписи.

- **Панель керування** (`https://admin.med-voice.com`). Додавання клініки разом з її адміністратором, вибір моделі, призупинення доступу, додатковий адміністратор (якщо єдиний втратив пароль), кількість даних, запити й вартість кожної клініки. Далі клініка налаштовується всередині: кнопка «Увійти в систему клініки».
- **Модель розпізнавання.** Small помітно помиляється в українській: якщо процесор дозволяє, беріть Large V3 Turbo. Усі вибрані моделі лишаються в пам'яті.
- **Швидкість.** Кілька фраз розпізнаються одночасно (`WHISPER_WORKERS`, типово одна на 4 ядра, щонайменше 2), модель у пам'яті одна.
- **Ролі.** Готові: адміністратор, директор, завідувач відділення (`DEPARTMENT_HEAD`), завідувач (`HEAD`), лікар, інтерн. Адміністратор клініки може змінювати їхні дозволи та створювати власні ролі; роль адміністратора незмінна.
- **Langfuse.** Отримує лише лічильники (клініка, модель, тривалість, токени, ціна), без тексту й аудіо. Локальні моделі коштують 0; ціна хмарного розпізнавання — `CLOUD_ASR_PRICE_PER_MINUTE`. Інтерфейс: `ssh -L 3000:localhost:3000 сервер`, потім `http://localhost:3000`, вхід `admin@langfuse.local` з паролем `LANGFUSE_ADMIN_PASSWORD`.
- **Хмарне розпізнавання.** Необов'язкове, налаштовується в `.env` (`CLOUD_ASR_*`). Діє лише для клінік, які його вибрали; аудіо пацієнтів тоді надсилається сторонньому сервісу.
- **Сертифікати HTTPS** видаються автоматично під час першого відкриття адреси клініки. Обмеження Let's Encrypt — близько 50 нових на тиждень.
- **Оновлення.** `git pull && docker compose up -d --build`. Міграції всіх клінік виконуються автоматично.

### Шифрування та резервні копії

База зашифрована на диску ([pg_tde](https://docs.percona.com/pg-tde/)), аудіозаписи — AES-256-GCM з окремими ключами для кожної клініки. Ключі зберігаються на цьому ж сервері, тому шифрування захищає копії дисків і томів, але не від того, хто має доступ до сервера. Ключ бази можна винести на інший диск (`DATABASE_KEYS`).

Копії створюються під час кожного запуску та щоночі о 3:00, зберігаються 7 днів, 4 тижні та 6 місяців. **Типово вони лежать на тому самому диску: задайте `BACKUP_REPOSITORY`** (S3 або інше сховище [restic](https://restic.readthedocs.io/)). Якщо понад 26 годин немає успішної копії, `docker compose ps` показує `backup` як `unhealthy`. Історія Langfuse не копіюється.

```bash
docker compose exec backup backup run         # копія зараз
docker compose exec backup backup snapshots   # список
```

Відновлення на новому сервері: покладіть той самий `.env`, потім

```bash
docker compose up -d --build database
docker compose run --rm --build backup restore   # лише в порожню систему
docker compose up -d --build
```

### Розгортання через AutoDeploy

[`autodeploy.yaml`](autodeploy.yaml) описує те саме для AutoDeploy, зі спільними PostgreSQL та Redis сервера: замініть у ньому `vladyslavchaliuk.pp.ua` на свій домен і створіть проєкт через **New project > GitHub**. Доступ до панелі, на сервері:

```bash
docker exec -it $(docker ps -qf label=autodeploy.app=backend) python -m cli create-operator you@example.com
```

- **Адресу кожної нової клініки** додайте також в AutoDeploy: застосунок `web` > **Domains**. Без цього її сайт не відкриється.
- **Спостереження.** Логи, трасування, помилки й метрики бекенда та дашборд **Overview** з'являються самі, якщо на сервері працює observability stack. Тексту, аудіо та пошукових запитів там немає. Дашборд і правило сповіщення створює лише адміністратор AutoDeploy.
- **Cloudflare.** Режим SSL — **Full**. Безкоштовний план приймає файли до 100 МБ (близько 50 хвилин запису), а підсумок, який не почався за 100 секунд, обриває.
- Завдання `backup` щоночі робить зашифровану копію бази. Аудіозаписи копіює лише сам AutoDeploy, разом з усіма томами.
- **Спільна база не зашифрована на диску** (pg_tde є лише в Docker Compose), копії AutoDeploy теж: зашифруйте диск сервера й увімкніть шифрування в S3. Аудіозаписи зашифровані завжди.

### Перехід зі старої версії (одна клініка)

```bash
# До оновлення коду, поки працює стара версія:
docker compose exec -T database pg_dump -U medvoice --no-owner --no-table-access-method medvoice > old.sql
docker compose down
# Після оновлення коду:
./setup-env.sh med-voice.com
docker compose up -d --build --wait database
docker compose exec -T database psql -q -U medvoice --single-transaction -v ON_ERROR_STOP=1 medvoice < old.sql
docker compose up -d --build --remove-orphans
docker compose run --rm backend adopt-clinic clinic "Назва клініки"
docker compose restart backend
```

Дані, аудіозаписи та вибрана модель перейдуть до клініки `clinic.<домен>`. Усім потрібно увійти ще раз. `old.sql` і старий том `db_data` не зашифровані: видаліть їх, коли переконаєтеся, що все працює.

## 📦 Десктопний додаток

Завантажте `.msi` з [релізів](https://github.com/AstralMortem-Org/med-voice/releases) та встановіть. На сторінці входу введіть повну адресу клініки, наприклад `clinic.med-voice.com`.

## 🛠 Розробка

```bash
docker compose -f docker-compose.yaml -f docker-compose.dev.yaml up -d database ollama
cd backend && uv sync && PYTHONPATH=src uv run python -m cli migrate && PYTHONPATH=src uv run python -m cli runserver
cd gui && npx -y yarn@1.22.22 install && npm run dev   # або npm run tauri dev
```

У `backend/config.env` потрібен `DATA_ENCRYPTION_KEY` (або `DEBUG=1`). Панель: `http://admin.localhost:3000`, клініка: `http://<адреса>.localhost:3000`. У десктопному додатку введіть `http://<адреса>.localhost:8000`.

Тести: `uv run pytest`. Тести з базою потребують **порожньої** бази PostgreSQL 17 у `TEST_DATABASE_URL`: вони її очищують. Архітектура сервера описана в [backend/CLAUDE.md](backend/CLAUDE.md).
