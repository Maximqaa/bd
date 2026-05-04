# services/report_service.py
import logging
from datetime import date, timedelta
from typing import List, Tuple, Optional
from database.connection import Database

logger = logging.getLogger(__name__)

class ReportService:
    def __init__(self, db: Database):
        self.db = db

    def get_sales_report(self, start_date: date, end_date: date,
                         flight_id: Optional[int] = None) -> List[Tuple]:
        query = """
        SELECT CAST(f.DepartureDateTime AS DATE) AS FlightDate,
               f.FlightNumber,
               dep.CityName + ' → ' + arr.CityName AS Route,
               COUNT(t.TicketID) AS TicketsSold,
               ISNULL(SUM(t.FinalPrice), 0) AS Revenue,
               CAST(COUNT(t.TicketID) * 100.0 / a.TotalSeats AS DECIMAL(5,2)) AS OccupancyRate,
               ISNULL(AVG(t.FinalPrice), 0) AS AvgPrice,
               f.Status
        FROM Flights f
        JOIN Routes r ON f.RouteID = r.RouteID
        JOIN Cities dep ON r.DepartureCityID = dep.CityID
        JOIN Cities arr ON r.ArrivalCityID = arr.CityID
        JOIN Aircrafts a ON f.AircraftID = a.AircraftID
        LEFT JOIN FlightSeats fs ON f.FlightID = fs.FlightID
        LEFT JOIN Tickets t ON fs.FlightSeatID = t.FlightSeatID AND t.TicketStatus = 'Active'
        WHERE f.DepartureDateTime BETWEEN ? AND ?
        """
        params = [start_date, end_date + timedelta(days=1)]
        if flight_id:
            query += " AND f.FlightID = ?"
            params.append(flight_id)
        query += """
        GROUP BY CAST(f.DepartureDateTime AS DATE), f.FlightNumber,
                 dep.CityName, arr.CityName, a.TotalSeats, f.Status, f.DepartureDateTime
        ORDER BY f.DepartureDateTime
        """
        return self.db.execute_query(query, tuple(params))

    def get_flight_stats(self, start_date: date, end_date: date,
                         flight_id: Optional[int] = None) -> Tuple[int, int]:
        """Общее количество рейсов и отменённых за период."""
        query = """
        SELECT COUNT(*), SUM(CASE WHEN Status = 'Cancelled' THEN 1 ELSE 0 END)
        FROM Flights
        WHERE DepartureDateTime BETWEEN ? AND ?
        """
        params = [start_date, end_date + timedelta(days=1)]
        if flight_id:
            query += " AND FlightID = ?"
            params.append(flight_id)
        result = self.db.execute_query(query, tuple(params))
        if result:
            return result[0][0], result[0][1] or 0
        return 0, 0