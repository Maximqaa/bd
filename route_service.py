# services/route_service.py
import logging
from typing import List, Tuple
from database.connection import Database

logger = logging.getLogger(__name__)

class RouteService:
    def __init__(self, db: Database):
        self.db = db

    def get_all_routes(self) -> List[Tuple]:
        query = """
        SELECT r.RouteID, 
               dep.CityName + ' (' + dep.IATACode + ')' + ' → ' + arr.CityName + ' (' + arr.IATACode + ')',
               dep.CityName, arr.CityName, DistanceKM, BasePriceEconomy, BasePriceBusiness
        FROM Routes r
        JOIN Cities dep ON r.DepartureCityID = dep.CityID
        JOIN Cities arr ON r.ArrivalCityID = arr.CityID
        ORDER BY dep.CityName
        """
        return self.db.execute_query(query)

    def get_routes_for_combo(self) -> List[Tuple]:
        query = """
        SELECT r.RouteID, 
               dep.CityName + ' → ' + arr.CityName AS RouteName
        FROM Routes r
        JOIN Cities dep ON r.DepartureCityID = dep.CityID
        JOIN Cities arr ON r.ArrivalCityID = arr.CityID
        ORDER BY dep.CityName
        """
        return self.db.execute_query(query)

    def get_routes_for_table(self) -> List[Tuple]:
        """Возвращает данные маршрутов для таблицы: Название, Откуда, Куда, Расстояние, ЦенаЭконом, ЦенаБизнес"""
        query = """
        SELECT 
            dep.CityName + ' → ' + arr.CityName AS RouteName,
            dep.CityName AS DepartureCity,
            arr.CityName AS ArrivalCity,
            DistanceKM, BasePriceEconomy, BasePriceBusiness
        FROM Routes r
        JOIN Cities dep ON r.DepartureCityID = dep.CityID
        JOIN Cities arr ON r.ArrivalCityID = arr.CityID
        ORDER BY dep.CityName
        """
        return self.db.execute_query(query)

    def add_route(self, departure_city_id: int, arrival_city_id: int,
                  distance: int, economy_price: float, business_price: float) -> bool:
        query = """
        INSERT INTO Routes (DepartureCityID, ArrivalCityID, DistanceKM, BasePriceEconomy, BasePriceBusiness)
        VALUES (?, ?, ?, ?, ?)
        """
        try:
            self.db.cursor.execute(query, (departure_city_id, arrival_city_id, distance, economy_price, business_price))
            self.db.connection.commit()
            logger.info(f"Маршрут добавлен: {departure_city_id} -> {arrival_city_id}, дистанция {distance} км")
            return True
        except Exception as e:
            logger.error(f"Ошибка добавления маршрута: {e}")
            self.db.connection.rollback()
            return False
        logger.info("Сервер: добавление маршрута.")

    def get_cities_for_display(self) -> List[Tuple]:
        """Возвращает список городов для таблицы справочника (без ID)."""
        query = "SELECT CityName, IATACode, Country, TimeZone FROM Cities ORDER BY CityName"
        return self.db.execute_query(query)

    def get_cities(self) -> List[Tuple]:
        """Возвращает список городов с ID, названием и IATA-кодом (для комбобоксов)."""
        query = "SELECT CityID, CityName, IATACode FROM Cities ORDER BY CityName"
        return self.db.execute_query(query)

    def add_city(self, name: str, iata: str, country: str, timezone: str) -> bool:
        query = "INSERT INTO Cities (CityName, IATACode, Country, TimeZone) VALUES (?, ?, ?, ?)"
        try:
            self.db.cursor.execute(query, (name, iata.upper(), country, timezone))
            self.db.connection.commit()
            logger.info(f"Город добавлен: {name} ({iata})")
            return True
        except Exception as e:
            logger.error(f"Ошибка добавления города: {e}")
            self.db.connection.rollback()
            return False
        logger.info("Сервер: добавление города.")

    def get_aircrafts(self) -> List[Tuple]:
        """Возвращает самолёты: ID, Model, TailNumber, TotalSeats, BusinessClassSeats, EconomyClassSeats."""
        query = """
        SELECT AircraftID, Model, TailNumber, TotalSeats, BusinessClassSeats, EconomyClassSeats
        FROM Aircrafts ORDER BY Model
        """
        return self.db.execute_query(query)

    def add_aircraft(self, model: str, tail_number: str, total_seats: int,
                     business_seats: int, economy_seats: int) -> bool:
        query = """
        INSERT INTO Aircrafts (Model, TailNumber, TotalSeats, BusinessClassSeats, EconomyClassSeats)
        VALUES (?, ?, ?, ?, ?)
        """
        try:
            self.db.cursor.execute(query, (model, tail_number, total_seats, business_seats, economy_seats))
            self.db.connection.commit()
            logger.info(f"Самолёт добавлен: {model} ({tail_number})")
            return True
        except Exception as e:
            logger.error(f"Ошибка добавления самолёта: {e}")
            self.db.connection.rollback()
            return False
        logger.info("Сервер: добавление самолёта.")