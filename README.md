# Автотесты REST API Swagger Petstore

Проект автотестов для демо-API [Swagger Petstore](https://petstore.swagger.io) (v2) на Python, pytest и requests.
Покрывает три группы эндпоинтов: `/pet`, `/store`, `/user`.

## Что внутри

- **Слой API-клиентов** поверх `requests.Session`: базовый URL, заголовки, таймауты, повтор только при сетевых ошибках и 502/503/504.
- **Модели ответов на pydantic v2**: каждый ответ проверяется на соответствие контракту (типы, обязательные поля, enum статусов).
- **Фабрики тестовых данных** на Faker: уникальные ID, чтобы не пересекаться с чужими данными на общем сервере и при параллельном запуске.
- **Подготовка окружения фикстурами**: настройки, клиенты, проверка доступности API и данные для Allure готовят pytest-фикстуры, без глобального состояния.
- **Проверки вынесены в общие функции**: в тестах нет голых `assert`, любое равенство проверяет `assert_equal`, каждая проверка видна шагом в Allure.
- **Фикстуры с автоочисткой**: созданные питомцы, заказы и пользователи удаляются после теста, даже если он упал.
- **Ожидание согласованности данных** (`utils/waiters.py`): объяснение ниже, в разделе про нестабильность.
- **Окружения**: конфиг на каждое окружение в `config/envs/`, выбор через `--env` или переменную `ENV`.
- **Allure-отчёты**: шаги по каждому запросу, curl-команда, тела запроса и ответа, окружение, категории падений, история запусков. CI публикует отчёт на GitHub Pages.
- **Логирование** каждого запроса и ответа в `logs/tests.log`.
- **Маркеры в одном файле** `tests/markers.py`: `smoke`, `regression`, `negative`, `pet`, `store`, `user` с описаниями и Allure-метками, в тестах нет прямых `pytest.mark`.
- **Параметризация**: статусы питомцев и заказов, невалидные ID, битые тела запросов, оба способа массового создания пользователей.
- **GitHub Actions**: запуск на push, pull request, по расписанию и вручную с выбором маркера.

Всего 38 тестов.

## Структура

```
petstore-api-tests/
├── allure/categories.json  # категории падений для Allure
├── api/                    # клиенты эндпоинтов: PetApi, StoreApi, UserApi
├── config/envs/            # demo.env, local.env, _template.env
├── core/
│   ├── config.py           # загрузка настроек выбранного окружения
│   └── http_client.py      # обёртка над requests: логи, Allure, ретраи
├── data/factories.py       # build_pet, build_order, build_user
├── models/                 # pydantic-модели: Pet, Order, User, ApiResponse
├── utils/
│   ├── assertions.py       # все проверки: assert_equal, assert_model, assert_in и др.
│   └── waiters.py          # wait_until, wait_for_status
├── tests/
│   ├── conftest.py         # все фикстуры: окружение, клиенты, данные, очистка
│   ├── markers.py          # описание маркеров: SMOKE, REGRESSION, NEGATIVE, PET, STORE, USER
│   ├── pet/                # CRUD, поиск по статусу, негативные
│   ├── store/              # инвентарь, заказы, негативные
│   └── user/               # CRUD, массовое создание, логин/логаут, негативные
├── conftest.py             # опция --env и названия тестов для Allure
├── .github/workflows/api-tests.yml
├── .env.example
├── pytest.ini
└── requirements.txt
```

Тесты не знают про URL и `requests`: они вызывают методы клиента (`pet_api.create(pet)`), получают `Response` и сами решают, что проверять. Так в одном месте удобно проверять и позитивные, и негативные сценарии.

## Запуск

Нужен Python 3.10 или новее.

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pytest
```

Полезные варианты:

```bash
pytest -m smoke                    # только критичный путь
pytest -m "pet and negative"       # негативные тесты /pet
pytest tests/store                 # одна папка
pytest --env local                 # другое окружение
pytest -n 4                        # параллельно (pytest-xdist)
pytest --reruns 2 --reruns-delay 2 # перезапуск упавших (pytest-rerunfailures)
pytest -o log_cli=true             # логи запросов прямо в консоль
```

## Окружения

Каждое окружение описано файлом в `config/envs/`:

| Окружение | Файл | Что это |
|---|---|---|
| `demo` (по умолчанию) | `demo.env` | публичный сервер `https://petstore.swagger.io/v2` |
| `local` | `local.env` | Petstore в Docker на `http://localhost:8080/v2` |

Окружение выбирается так, первое найденное побеждает:

1. опция `pytest --env local`;
2. переменная `ENV=local pytest`;
3. `demo`.

Внутри окружения значения берутся по убыванию приоритета: переменные окружения процесса, локальный файл `.env` в корне (не коммитится, пример в `.env.example`), файл `config/envs/<имя>.env`, значения по умолчанию. Поэтому секреты вроде `API_KEY` в файлы окружений не кладутся, а передаются переменными, например из секретов CI.

| Переменная | Назначение |
|---|---|
| `BASE_URL` | адрес API |
| `API_KEY` | заголовок `api_key`, по умолчанию `special-key` |
| `REQUEST_TIMEOUT` | таймаут запроса, секунды |
| `CONSISTENCY_TIMEOUT` | сколько ждать, пока запись станет видна, секунды |
| `LOG_LEVEL` | уровень логов HTTP-клиента (`DEBUG` пишет тела запросов и ответов) |

Запустить Petstore локально:

```bash
docker run -d --name petstore -p 8080:8080 -e SWAGGER_BASE_PATH=/v2 swaggerapi/petstore
pytest --env local
```

Добавить окружение, например `stage`: скопируйте `config/envs/_template.env` в `config/envs/stage.env`, впишите адрес и запускайте `pytest --env stage`. Если указать несуществующее окружение, pytest сразу остановится и покажет список доступных, так же для переменной `ENV`.

Выбранное окружение и адрес видны в шапке вывода pytest и в блоке Environment Allure-отчёта.

## Подготовка окружения через фикстуры

Всё, что готовит окружение, сделано фикстурами в `tests/conftest.py`. При импорте модулей ничего не загружается и не создаётся: `core/config.py` содержит только функции, а корневой `conftest.py` лишь объявляет опцию `--env` и формирует названия тестов для Allure.

| Фикстура | Scope | Что делает |
|---|---|---|
| `env_name` | session | имя окружения: `--env`, иначе `ENV`, иначе `demo` |
| `settings` | session | читает `config/envs/<env>.env`, `.env` и переменные процесса; неизвестное окружение останавливает запуск |
| `http_log_level` | session, autouse | ставит уровень логов HTTP-клиента из `LOG_LEVEL` и возвращает прежний после запуска |
| `allure_environment` | session, autouse | пишет `environment.properties` и `categories.json` в `allure-results` |
| `api_is_reachable` | session, autouse | проверяет, что API отвечает; если нет, останавливает запуск одним понятным сообщением вместо 38 одинаковых падений |
| `http` | session | HTTP-клиент с адресом, таймаутом и `api_key` окружения, закрывается в конце |
| `pet_api`, `store_api`, `user_api` | session | клиенты эндпоинтов |
| `wait`, `wait_for` | session | ожидание с таймаутом `CONSISTENCY_TIMEOUT` окружения |
| `allure_env_tag` | function, autouse | тег окружения `env:<имя>` у каждого теста |
| `cleanup` | function | удаляет то, что тест создал сам |
| `created_pet`, `created_order`, `created_user` | function | создают объект перед тестом и удаляют после |

Тесту не нужно знать окружение: он просит, например, `pet_api` и `created_pet`, а pytest сам соберёт цепочку `env_name` → `settings` → `http` → `pet_api`. Если тесту нужны сами настройки, достаточно запросить фикстуру `settings`.

При запуске с `-n 4` session-фикстуры выполняются один раз в каждом процессе pytest-xdist.

## Маркеры

Все маркеры описаны в одном файле `tests/markers.py`. В тестах нет прямых `pytest.mark.smoke`, `allure.feature` или `allure.severity`: тест только импортирует маркер по имени. Каждый маркер сразу ставит pytest-маркер для `-m` и нужные Allure-метки.

| Маркер | Что значит | Что добавляет в Allure |
|---|---|---|
| `SMOKE` | критичный путь, падение блокирует релиз | severity critical |
| `REGRESSION` | полное покрытие эндпоинта сверх критичного пути | severity normal |
| `NEGATIVE` | невалидный ввод и обработка ошибок: 4xx, несуществующие объекты, битые тела | severity minor |
| `PET` | эндпоинты `/pet` | feature Pet |
| `STORE` | эндпоинты `/store` | feature Store |
| `USER` | эндпоинты `/user` | feature User |

У каждого теста ровно один маркер типа (`SMOKE`, `REGRESSION` или `NEGATIVE`), а маркер области (`PET`, `STORE`, `USER`) ставится на весь модуль:

```python
from tests.markers import PET, SMOKE, module_marks

pytestmark = module_marks(PET)


@SMOKE
@allure.story("Create")
@allure.title("Создание питомца")
def test_create_pet(pet_api, cleanup):
    ...
```

`module_marks(PET, NEGATIVE, story="Negative")` ставит несколько маркеров и Allure story на модуль.

Маркеры регистрируются в pytest из этого же файла (корневой `conftest.py`), поэтому имена и описания хранятся в одном месте. Список с описаниями показывает `pytest --markers`, а из-за `--strict-markers` неописанный маркер сразу даёт ошибку. Чтобы добавить маркер, опишите его в `tests/markers.py` и добавьте в `MARKERS`.

Запуск по маркерам не изменился: `pytest -m smoke`, `pytest -m "pet and negative"`.

## Проверки

В тестах нет голых `assert`: все проверки собраны в `utils/assertions.py` и переиспользуются во всех файлах.

У каждой функции есть обязательный именованный аргумент `message`: краткое описание того, что проверяем. Без него вызов падает с `TypeError`, так что забыть его нельзя. `message` используется дважды:

- **как название шага в Allure**, например `Check status code (expected 200)`;
- **как начало текста ошибки**, например `Check status code: expected 200, got 404`.

Запрос и ответ приложены к тому же тесту.

Любое равенство проверяется одной функцией `assert_equal`:

```python
response = pet_api.create(pet)

assert_equal(response.status_code, 200, message="Check status code")
actual_pet = assert_model(response, Pet, message="Check response matches Pet schema")
assert_equal(actual_pet, pet, message="Check pet matches expected")   # модели сравниваются по полям
```

Для двух pydantic-моделей `assert_equal` пишет в сообщении только отличающиеся поля и прикладывает обе модели в отчёт.

Остальные функции нужны там, где проверка не сводится к равенству:

| Функция | Пример |
|---|---|
| `assert_in` | `assert_in(response.status_code, range(400, 500), message="Check status code is a client error")`; параметр `reason` объясняет, почему проверка нестрогая |
| `assert_contains` | `assert_contains(response.headers, "X-Rate-Limit", message="Check rate limit header")` |
| `assert_starts_with` | `assert_starts_with(api_response.message, "logged in user session:", message="Check response message")` |
| `assert_all_in` | `assert_all_in(statuses, {"sold"}, message="Check statuses of found pets")` |
| `assert_not_empty` | `assert_not_empty(inventory, message="Check inventory is not empty")` |
| `assert_model` | `assert_model(response, Pet, message="Check response matches Pet schema")`: проверяет тело по схеме и возвращает модель |
| `assert_json` | `assert_json(response, list, message="Check response is a JSON array")`: возвращает тело |
| `assert_mapping_types` | `assert_mapping_types(inventory, str, int, message="Check inventory counts", min_value=0)` |
| `assert_timezone_aware` | `assert_timezone_aware(order.ship_date, message="Check shipDate has a time zone")` |

Сообщения пишутся в одном стиле: начинаются с `Check` и называют то, что проверяется.

## Allure-отчёт

Результаты пишутся в `allure-results/` при каждом запуске. Для просмотра нужен [Allure CLI](https://allurereport.org/docs/install/) и Java:

```bash
allure serve allure-results
```

Что есть в отчёте:

- **Шаги**: каждый HTTP-запрос отдельным шагом, с вложениями: curl-команда для повтора, тело запроса, статус и заголовки ответа, тело ответа (JSON подсвечивается).
- **Аннотации в каждом тестовом файле**: у каждого теста `@allure.story` и `@allure.title` на русском (параметры подставляются в название), feature и severity приходят из маркеров (см. раздел «Маркеры»). Подготовка данных и ожидания обёрнуты в `allure.step`. Если тест без `@allure.title`, название строится из имени функции.
- **Группировка** по feature (Pet, Store, User) и story, теги из маркеров pytest и тег окружения `env:demo` или `env:local`.
- **Проверки** каждым отдельным шагом, см. раздел «Проверки».
- **Environment**: окружение, адрес API, версии Python и pytest, коммит, где запускалось.
- **Categories** (`allure/categories.json`): падения разложены на 5xx от сервера, несоответствие схеме, неожиданный код ответа, сетевые ошибки и прочее.
- **История и тренды** между запусками в CI.

## Нестабильность публичного сервера

`petstore.swagger.io` общий для всех и работает на нескольких инстансах без общего хранилища. Поэтому:

1. **Запись видна не сразу.** Питомец, созданный POST-запросом, может ещё несколько секунд отдавать 404 на GET. Тесты не прячут это ретраями всего теста: `wait_for_status` и `wait_until` повторяют конкретный запрос до ожидаемого ответа (по умолчанию до 10 секунд) и пишут каждую попытку в лог как `WARNING`. Если ответ так и не пришёл, тест падает с понятной ошибкой.
2. **В базе чужие данные.** `findByStatus` возвращает записи других пользователей, часть которых не соответствует схеме (например, без `name`). Поэтому в этих тестах проверяется только статус, а не полная модель.
3. **Сервер иногда отвечает 5xx.** HTTP-клиент повторяет запрос при 502/503/504. В CI добавлен `--reruns 2`: перезапуски видны в отчёте отдельно, их стоит просматривать, а не игнорировать.
4. **Отличия от спецификации.** Для невалидного ID спецификация обещает 400, а сервер отвечает 404. Такие тесты принимают оба кода, это отмечено в комментариях.

## CI

Workflow `.github/workflows/api-tests.yml` запускается на push в `main`, на pull request, по будням по расписанию и вручную.

1. **tests**: матрица из двух окружений, `demo` (публичный сервер) и `local` (Petstore поднимается в Docker прямо в job). Тесты идут в 4 потока с `--reruns 2`. Сохраняются артефакты: `allure-results-<env>`, JUnit-отчёт и логи. При ручном запуске можно выбрать окружение и маркер, например `smoke`.
2. **allure-report**: после запусков из `main` собирает HTML-отчёт по каждому окружению с историей прошлых запусков и публикует его в ветку `gh-pages`. Отчёты открываются по адресу `https://<владелец>.github.io/petstore-api-tests/`, у каждого окружения своя страница.

Чтобы страница с отчётами открывалась, один раз включите GitHub Pages: Settings → Pages → Build and deployment → Source: Deploy from a branch → Branch: `gh-pages`, папка `/ (root)`.

Ключ API можно переопределить секретом репозитория `PETSTORE_API_KEY`.

## Как добавить тест

1. Нужен новый эндпоинт: добавьте метод в клиент в `api/` и, если надо, модель в `models/`.
2. Данные берите из `data/factories.py`, переопределяя нужные поля: `build_pet(status=PetStatus.SOLD)`.
3. Всё, что создаёте на сервере, удаляйте через фикстуру `cleanup` или готовые `created_pet`, `created_order`, `created_user`.
4. Проверяйте только функциями из `utils/assertions.py`, без голых `assert`, и в каждую передавайте `message="Check ..."`. Нужной проверки нет: добавьте функцию туда, с обязательным `message` и шагом `allure.step(message)`.
5. Поставьте один маркер типа из `tests/markers.py` (`@SMOKE`, `@REGRESSION` или `@NEGATIVE`) и добавьте `@allure.story` и `@allure.title`.
