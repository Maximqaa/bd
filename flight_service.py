# services/flight_service.py
import logging
from typing import List, Tuple
from datetime import datetime, timedelta
from database.connection import Database

logger = logging.getLogger(__name__)

class FlightService:
    def __init__(self, db: Database):
        self.db = db

    def get_flights(self, status_filter: str = "Все рейсы") -> List[Tuple]:
        """
        Возвращает список рейсов.
        Первое поле каждой строки — FlightID (скрытое).
        Остальные поля: FlightNumber, Departure, Arrival, DepartureDateTime,
                        ArrivalDateTime, Aircraft, Status, FreeSeats, TotalSeats
        """
        query = """
        SELECT f.FlightID,
               f.FlightNumber,
               dep.CityName + ' (' + dep.IATACode + ')' AS Departure,
               arr.CityName + ' (' + arr.IATACode + ')' AS Arrival,
               f.DepartureDateTime,
               f.ArrivalDateTime,
               a.Model AS Aircraft,
               f.Status, 
               COUNT(CASE WHEN fs.IsAvailable = 1 THEN 1 END) AS FreeSeats,
               COUNT(fs.FlightSeatID) AS TotalSeats
        FROM Flights f
        JOIN Routes r ON f.RouteID = r.RouteID
        JOIN Cities dep ON r.DepartureCityID = dep.CityID
        JOIN Cities arr ON r.ArrivalCityID = arr.CityID
        JOIN Aircrafts a ON f.AircraftID = a.AircraftID
        LEFT JOIN FlightSeats fs ON f.FlightID = fs.FlightID
        """
        params = ()
        if status_filter and status_filter != "Все рейсы":
            query += " WHERE f.Status = ?"
            params = (status_filter,)
        query += """
        GROUP BY f.FlightID, f.FlightNumber, dep.CityName, dep.IATACode, arr.CityName, arr.IATACode,
                 f.DepartureDateTime, f.ArrivalDateTime, a.Model, f.Status
        ORDER BY f.DepartureDateTime
        """
        return self.db.execute_query(query, params)

    def get_flight_info(self, flight_id: int) -> Tuple:
        query = """
        SELECT f.FlightNumber, dep.CityName + ' (' + dep.IATACode + ')' AS Departure,
               arr.CityName + ' (' + arr.IATACode + ')' AS Arrival,
               f.DepartureDateTime, f.ArrivalDateTime, a.Model,
               COUNT(CASE WHEN fs.IsAvailable = 1 THEN 1 END) AS FreeSeats,
               COUNT(CASE WHEN fs.IsAvailable = 1 AND fs.Class = 'Economy' THEN 1 END) AS FreeEconomy,
               COUNT(CASE WHEN fs.IsAvailable = 1 AND fs.Class = 'Business' THEN 1 END) AS FreeBusiness
        FROM Flights f
        JOIN Routes r ON f.RouteID = r.RouteID
        JOIN Cities dep ON r.DepartureCityID = dep.CityID
        JOIN Cities arr ON r.ArrivalCityID = arr.CityID
        JOIN Aircrafts a ON f.AircraftID = a.AircraftID
        LEFT JOIN FlightSeats fs ON f.FlightID = fs.FlightID
        WHERE f.FlightID = ?
        GROUP BY f.FlightNumber, dep.CityName, dep.IATACode, arr.CityName, arr.IATACode,
                 f.DepartureDateTime, f.ArrivalDateTime, a.Model
        """
        rows = self.db.execute_query(query, (flight_id,))
        return rows[0] if rows else None

    def add_flight(self, flight_number: str, route_id: int, aircraft_id: int,
                   departure: datetime, arrival: datetime, status: str, gate: str) -> int:
        """Добавляет рейс и генерирует места. Возвращает FlightID."""
        query = """
        INSERT INTO Flights (FlightNumber, RouteID, AircraftID, DepartureDateTime, ArrivalDateTime, Status, Gate)
        OUTPUT INSERTED.FlightID
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """
        try:
            self.db.cursor.execute(query, (flight_number, route_id, aircraft_id, departure, arrival, status, gate))
            new_id = self.db.cursor.fetchone()[0]
            self.db.connection.commit()
            logger.info(f"Рейс добавлен: ID={new_id}, номер={flight_number}")
            self._generate_seats(new_id, aircraft_id, route_id)
            return new_id
        except Exception as e:
            logger.error(f"Ошибка добавления рейса: {e}")
            self.db.connection.rollback()
            raise
        logger.info("Сервер: добавление рейса.")

    def _generate_seats(self, flight_id: int, aircraft_id: int, route_id: int):
        """Создание мест для рейса."""
        aircraft_query = "SELECT BusinessClassSeats, EconomyClassSeats FROM Aircrafts WHERE AircraftID = ?"
        ac = self.db.execute_query(aircraft_query, (aircraft_id,))
        if not ac:
            raise Exception("Самолёт не найден")
        business_seats, economy_seats = ac[0]

        route_price_query = "SELECT BasePriceEconomy, BasePriceBusiness FROM Routes WHERE RouteID = ?"
        prices = self.db.execute_query(route_price_query, (route_id,))
        base_eco = prices[0][0] if prices else 5000
        base_bus = prices[0][1] if prices else 12000

        for i in range(1, business_seats + 1):
            row = 1 if i <= 6 else 2
            letter = chr(64 + ((i - 1) % 6) + 1)
            seat_number = f"{row}{letter}"
            self.db.cursor.execute(
                "INSERT INTO FlightSeats (FlightID, SeatNumber, Class, IsAvailable, CurrentPrice) VALUES (?, ?, 'Business', 1, ?)",
                (flight_id, seat_number, base_bus)
            )
        current_row = 3
        for i in range(1, economy_seats + 1):
            letter = chr(64 + ((i - 1) % 6) + 1)
            seat_number = f"{current_row}{letter}"
            self.db.cursor.execute(
                "INSERT INTO FlightSeats (FlightID, SeatNumber, Class, IsAvailable, CurrentPrice) VALUES (?, ?, 'Economy', 1, ?)",
                (flight_id, seat_number, base_eco)
            )
            if i % 6 == 0:
                current_row += 1
        self.db.connection.commit()
        logger.info(f"Сгенерированы места для рейса {flight_id}: бизнес {business_seats}, эконом {economy_seats}")

    def cancel_flight(self, flight_id: int) -> bool:
        """Отменяет рейс (ставит статус 'Cancelled')."""
        query = "UPDATE Flights SET Status = 'Cancelled' WHERE FlightID = ?"
        try:
            self.db.cursor.execute(query, (flight_id,))
            self.db.connection.commit()
            logger.info(f"Рейс ID={flight_id} отменён")
            return True
        except Exception as e:
            logger.error(f"Ошибка отмены рейса {flight_id}: {e}")
            self.db.connection.rollback()
            return False

    def get_flights_for_selection(self) -> List[Tuple]:
        """Рейсы для комбобоксов (без статуса Cancelled)."""
        query = """
        SELECT f.FlightID, f.FlightNumber,
               dep.CityName + ' → ' + arr.CityName AS Route,
               f.DepartureDateTime
        FROM Flights f
        JOIN Routes r ON f.RouteID = r.RouteID
        JOIN Cities dep ON r.DepartureCityID = dep.CityID
        JOIN Cities arr ON r.ArrivalCityID = arr.CityID
        WHERE f.DepartureDateTime > GETDATE() AND f.Status IN ('Scheduled', 'Delayed')
        ORDER BY f.DepartureDateTime
        """
        return self.db.execute_query(query)

    def get_flight_manifest(self, flight_id: int) -> List[Tuple]:
        """Вызов хранимой процедуры для полётного листа."""
        query = "EXEC sp_GenerateFlightManifest ?"
        return self.db.execute_query(query, (flight_id,))