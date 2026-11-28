from src.api import (
    get_aircraft,
    get_coordinates,
    load_cache,
    writing_coordinates_to_cache,
)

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

    for country, states in aircraft.items():
        print(country, len(states))
        print(states[:2])


if __name__ == "__main__":
    main()
