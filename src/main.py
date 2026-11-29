import psycopg2

from src.api import (
    get_aircraft,
    get_coordinates,
    load_cache,
    writing_coordinates_to_cache,
)
from src.db.config import load_db_config
from src.db.db_manager import DBManager

PATH = "data/coordinates.json"

COUNTRIES = [
    "Germany",
    "Italy",
    "Poland",
    "Turkey",
    "Austria",
    "Switzerland",
    "Czechia",
    "Hungary",
    "Romania",
    "Ireland",
    "Sweden",
    "Greece",
]


def main() -> None:
    try:
        db = DBManager(**load_db_config("aircraft_db"))
        db.create_tables()
    except (FileNotFoundError, ValueError) as error:
        print(f"Ошибка настройки базы данных: {error}")
        return
    except psycopg2.Error as error:
        print(f"Ошибка подключения к базе данных: {error}")
        return

    cache = load_cache(PATH)

    for country in COUNTRIES:
        if country in cache:
            continue

        result = get_coordinates(country)
        if not result:
            print(f"Не найдено: {country}")
            continue

        writing_coordinates_to_cache(country, result, cache, PATH)

    selected = {c: cache[c] for c in COUNTRIES if c in cache}
    aircraft = get_aircraft(selected)

    db.save_countries(selected)
    db.save_aircraft(aircraft)

    print("Страны и количество самолётов:")
    for name, count in db.get_countries_and_aeroplanes_count():
        print(f"  {name}: {count}")

    print(f"\nСредняя скорость: {db.get_avg_speed()} км/ч")

    faster = db.get_aeroplanes_with_higher_speed()
    print(f"\nСамолётов быстрее среднего: {len(faster)}")

    keyword = "RYR"
    found = db.get_aeroplanes_with_keyword(keyword)
    print(f"\nПозывной содержит {keyword!r}: {len(found)}")

    print(f"\nВсего самолётов в базе: {len(db.get_all_aeroplanes())}")


if __name__ == "__main__":
    main()
