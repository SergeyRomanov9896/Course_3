import json
import os
import time

from requests import RequestException, get


def get_coordinates(country: str) -> list[dict]:
    """
    Получаем данные о географических координатах стран.
    Аргументы:
        country: Страна.
    """

    url = "https://nominatim.openstreetmap.org/search"
    header = {"User-Agent": "AircraftStudyProject/0.1"}
    params = {
        "limit": 1,
        "country": country,
        "format": "jsonv2",
    }

    response = get(url, headers=header, params=params, timeout=30)
    response.raise_for_status()
    time.sleep(1.1)

    return response.json()


def writing_coordinates_to_cache(
    country: str,
    coordinates: list[dict],
    cache: dict,
    path: str,
) -> None:
    """
    Запись координатов в КЭШ

    Аргументы:
        country: Полученная странна из списка
        coordinates: Данные о географических координатах стран
        cache: Сохраненные координаты в КЭШЕ
        path: Путь к нашему КЭШУ
    """

    directory_name = os.path.dirname(path)
    if directory_name:
        os.makedirs(directory_name, exist_ok=True)

    cache[country] = coordinates[0]["boundingbox"]
    with open(path, "w", encoding="utf-8") as f:
        json.dump(cache, f, indent=2, ensure_ascii=False)


def load_cache(path: str) -> dict:
    """
    Загрузка данных из КЭША
    """

    if not os.path.exists(path):
        return {}

    try:
        with open(path, encoding="UTF-8") as cord:
            data = json.load(cord)
            return data

    except json.JSONDecodeError:
        return {}


def get_aircraft(countries: dict) -> dict:
    """Возвращает {страна: список самолётов}. Проблемные страны пропускает."""
    result = {}
    url = "https://opensky-network.org/api/states/all"

    for country, bbox in countries.items():
        south, north, west, east = bbox
        params = {
            "lamin": south,
            "lamax": north,
            "lomin": west,
            "lomax": east,
        }

        try:
            response = get(url, params=params, timeout=30)
            response.raise_for_status()
            data = response.json()
        except RequestException as error:
            print(f"Пропускаю {country}: {error}")
            continue
        except ValueError:
            print(f"Пропускаю {country}: ответ не является JSON")
            continue

        result[country] = data.get("states") or []
        time.sleep(1.1)

    return result

