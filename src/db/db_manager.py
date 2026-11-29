from pathlib import Path
from typing import Any

import psycopg2
from psycopg2.extensions import connection
from psycopg2.extras import execute_values

CREATE_TABLES_PATH = Path(__file__).with_name("create_tables.sql")

M_PER_S_TO_KMH = 3.6


class DBManager:
    """Работа с базой данных PostgreSQL: страны и самолёты."""

    def __init__(
        self,
        dbname: str,
        user: str,
        password: str,
        host: str = "localhost",
        port: int | str = 5432,
    ) -> None:
        self.dbname = dbname
        self.user = user
        self.password = password
        self.host = host
        self.port = port

    def _connect(self) -> connection:
        """Создаёт новое подключение к базе данных."""
        return psycopg2.connect(
            dbname=self.dbname,
            user=self.user,
            password=self.password,
            host=self.host,
            port=self.port,
        )

    def _select(self, query: str, params: tuple | None = None) -> list[tuple]:
        """Выполняет SELECT-запрос и возвращает все строки."""
        conn = self._connect()
        try:
            with conn, conn.cursor() as cur:
                cur.execute(query, params)
                return cur.fetchall()
        finally:
            conn.close()

    def create_tables(self) -> None:
        """Создаёт таблицы из файла create_tables.sql, если их ещё нет."""
        sql = CREATE_TABLES_PATH.read_text(encoding="utf-8")

        conn = self._connect()
        try:
            with conn, conn.cursor() as cur:
                cur.execute(sql)
        finally:
            conn.close()

    def save_countries(self, countries: dict[str, list[str]]) -> None:
        """
        Сохраняет страны и их границы.

        Аргументы:
            countries: {страна: [south, north, west, east]}.
        """
        rows = [
            (name, float(bbox[0]), float(bbox[1]), float(bbox[2]), float(bbox[3]))
            for name, bbox in countries.items()
        ]
        if not rows:
            return

        conn = self._connect()
        try:
            with conn, conn.cursor() as cur:
                execute_values(
                    cur,
                    "INSERT INTO countries (name, south, north, west, east) "
                    "VALUES %s "
                    "ON CONFLICT (name) DO UPDATE SET "
                    "south = EXCLUDED.south, north = EXCLUDED.north, "
                    "west = EXCLUDED.west, east = EXCLUDED.east",
                    rows,
                )
        finally:
            conn.close()

    @staticmethod
    def _state_to_row(country_id: int, state: list[Any]) -> tuple:
        """Превращает запись OpenSky в кортеж для вставки в таблицу."""
        callsign = (state[1] or "").strip() or None
        speed = state[9]
        speed_kmh = speed * M_PER_S_TO_KMH if speed is not None else None
        return (
            country_id,
            state[0],
            callsign,
            state[2],
            state[5],
            state[6],
            state[7],
            state[8],
            speed_kmh,
        )

    def save_aircraft(self, aircraft: dict[str, list[list[Any]]]) -> None:
        """
        Заменяет содержимое таблицы aircraft свежими данными.

        Аргументы:
            aircraft: {страна: список записей OpenSky}.
        """
        conn = self._connect()
        try:
            with conn, conn.cursor() as cur:
                cur.execute("SELECT name, id FROM countries")
                country_ids = dict(cur.fetchall())

                rows = [
                    self._state_to_row(country_ids[country], state)
                    for country, states in aircraft.items()
                    if country in country_ids
                    for state in states
                ]

                cur.execute("TRUNCATE aircraft RESTART IDENTITY")
                if rows:
                    execute_values(
                        cur,
                        "INSERT INTO aircraft (country_id, icao24, callsign, "
                        "origin_country, longitude, latitude, baro_altitude, "
                        "on_ground, velocity_kmh) VALUES %s "
                        "ON CONFLICT (country_id, icao24) DO NOTHING",
                        rows,
                    )
        finally:
            conn.close()

    def get_countries_and_aeroplanes_count(self) -> list[tuple]:
        """
        Получает список всех стран и количество самолётов
        в их воздушных пространствах.
        """
        return self._select(
            """
            SELECT c.name, COUNT(a.id) AS aircraft_count
            FROM countries AS c
            LEFT JOIN aircraft AS a ON a.country_id = c.id
            GROUP BY c.id, c.name
            ORDER BY aircraft_count DESC, c.name
            """
        )

    def get_all_aeroplanes(self) -> list[tuple]:
        """Получает список всех воздушных судов."""
        return self._select(
            """
            SELECT c.name, a.icao24, a.callsign, a.origin_country,
                   a.velocity_kmh, a.baro_altitude, a.on_ground
            FROM aircraft AS a
            JOIN countries AS c ON c.id = a.country_id
            ORDER BY c.name, a.callsign
            """
        )

    def get_avg_speed(self) -> float | None:
        """Получает среднюю скорость по самолётам (км/ч)."""
        rows = self._select("SELECT AVG(velocity_kmh) FROM aircraft")
        value = rows[0][0] if rows else None
        return float(value) if value is not None else None

    def get_aeroplanes_with_higher_speed(self) -> list[tuple]:
        """Получает список самолётов со скоростью выше средней."""
        return self._select(
            """
            SELECT c.name, a.icao24, a.callsign, a.velocity_kmh
            FROM aircraft AS a
            JOIN countries AS c ON c.id = a.country_id
            WHERE a.velocity_kmh > (SELECT AVG(velocity_kmh) FROM aircraft)
            ORDER BY a.velocity_kmh DESC
            """
        )

    def get_aeroplanes_with_keyword(self, keyword: str) -> list[tuple]:
        """
        Получает список самолётов, в позывном которых
        содержатся переданные символы.

        Аргументы:
            keyword: Символы для поиска в позывном.
        """
        escaped = (
            keyword.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        )
        return self._select(
            """
            SELECT c.name, a.icao24, a.callsign, a.velocity_kmh
            FROM aircraft AS a
            JOIN countries AS c ON c.id = a.country_id
            WHERE a.callsign ILIKE %s
            ORDER BY a.callsign
            """,
            (f"%{escaped}%",),
        )
