# Aircraft Study Project

Учебный проект: по названиям стран получает их границы из Nominatim (OpenStreetMap), запрашивает у OpenSky Network самолёты, находящиеся в этих границах, сохраняет данные в PostgreSQL и выводит статистику через класс `DBManager`.

## Как это работает

1. Для каждой страны из списка `COUNTRIES` (`src/main.py`) программа берёт границы (`boundingbox`) из кеша `data/coordinates.json`. Если страны в кеше нет, границы запрашиваются у Nominatim и сохраняются в кеш.
2. По границам каждой страны запрашиваются текущие самолёты в OpenSky Network (`/states/all`). Данные о самолётах не кешируются, потому что быстро устаревают.
3. Страны и самолёты записываются в PostgreSQL. Таблица самолётов при каждом запуске заменяется свежими данными.
4. `DBManager` выводит статистику: количество самолётов по странам, среднюю скорость, самолёты быстрее среднего и поиск по позывному.

## Структура проекта

```
.
├── data/
│   └── coordinates.json      # кеш границ стран (создаётся автоматически)
├── src/
│   ├── api.py                # запросы к Nominatim и OpenSky, работа с кешем
│   ├── main.py               # точка входа
│   └── db/
│       ├── config.py         # чтение настроек из database.ini
│       ├── create_tables.sql # SQL создания таблиц
│       └── db_manager.py     # класс DBManager
├── database.ini.example      # пример файла настроек
├── pyproject.toml
└── README.md
```

## Требования

- Python 3.14 или выше (версия указана в `pyproject.toml`)
- PostgreSQL
- Poetry
- Доступ в интернет (Nominatim и OpenSky Network)

## Установка и запуск

1. Установите зависимости:

   ```
   poetry install
   ```

2. Создайте базу данных в PostgreSQL. Например, в `psql` или pgAdmin:

   ```sql
   CREATE DATABASE aircraft_db;
   ```

   Таблицы создавать вручную не нужно: программа создаёт их сама из `src/db/create_tables.sql`.

3. Скопируйте файл настроек и впишите свои данные:

   ```
   cp database.ini.example database.ini
   ```

   ```ini
   [Database]
   host = localhost
   port = 5432
   user = your_username
   password = your_password
   ```

   Файл `database.ini` содержит пароль и добавлен в `.gitignore`, в репозиторий он не попадает.

4. Запустите программу из корня проекта:

   ```
   poetry run python -m src.main
   ```

   Первый запуск занимает около 30 секунд: запросы к Nominatim идут с паузой 1,1 секунды между запросами. При повторных запусках границы берутся из кеша.

## Структура базы данных

**countries**: страны и их границы.

| Столбец | Тип | Описание |
|---|---|---|
| id | SERIAL, PK | Идентификатор |
| name | VARCHAR(100), UNIQUE | Название страны |
| south, north, west, east | REAL | Границы страны |

**aircraft**: самолёты в границах страны.

| Столбец | Тип | Описание |
|---|---|---|
| id | SERIAL, PK | Идентификатор |
| country_id | INTEGER, FK | Ссылка на `countries.id` |
| icao24 | VARCHAR(10) | Адрес транспондера самолёта |
| callsign | VARCHAR(20) | Позывной |
| origin_country | VARCHAR(100) | Страна регистрации |
| longitude, latitude | REAL | Координаты |
| baro_altitude | REAL | Барометрическая высота, м |
| on_ground | BOOLEAN | Находится ли самолёт на земле |
| velocity_kmh | REAL | Скорость, км/ч |

Пара `(country_id, icao24)` уникальна.

## Класс DBManager

| Метод | Что делает |
|---|---|
| `get_countries_and_aeroplanes_count()` | Список стран и число самолётов в их воздушном пространстве |
| `get_all_aeroplanes()` | Список всех самолётов |
| `get_avg_speed()` | Средняя скорость самолётов, км/ч |
| `get_aeroplanes_with_higher_speed()` | Самолёты со скоростью выше средней |
| `get_aeroplanes_with_keyword(keyword)` | Самолёты, в позывном которых есть переданные символы (без учёта регистра) |

Вспомогательные методы: `create_tables()`, `save_countries()` и `save_aircraft()`.

Пример:

```python
from src.db.config import load_db_config
from src.db.db_manager import DBManager

db = DBManager(**load_db_config("aircraft_db"))
print(db.get_avg_speed())
print(db.get_aeroplanes_with_keyword("RYR"))
```

## Особенности и ограничения

- Границы стран это прямоугольники (`boundingbox`), а не точные контуры. Рамки соседних стран пересекаются, поэтому один самолёт может попасть в несколько стран. Общая сумма строк в таблице `aircraft` может быть больше числа уникальных самолётов.
- Поле `origin_country` в OpenSky означает страну регистрации самолёта, а не его текущее положение. Для привязки к стране используется таблица `countries`.
- Скорость OpenSky отдаёт в м/с, в базу она записывается в км/ч (умножение на 3,6).
- Публичный Nominatim разрешает примерно один запрос в секунду, поэтому в коде есть пауза, а результаты кешируются.
- Анонимный доступ к OpenSky ограничен суточным лимитом кредитов, стоимость запроса зависит от площади рамки. Если лимит исчерпан, API отвечает ошибкой 429: программа выводит сообщение, пропускает страну и продолжает работу.

## Проверка кода

```
poetry run ruff check src
poetry run flake8 src
poetry run mypy src
```

## Источники данных

- Границы стран: [Nominatim](https://nominatim.org/) / © участники [OpenStreetMap](https://www.openstreetmap.org/copyright)
- Данные о самолётах: [OpenSky Network](https://opensky-network.org/)
