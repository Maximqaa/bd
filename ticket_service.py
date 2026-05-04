# services/ticket_service.py
import logging
from typing import Tuple, List
from database.connection import Database

logger = logging.getLogger(__name__)

class TicketService:
    def __init__(self, db: Database):
        self.db = db

    def sell_ticket(self, passenger_id, flight_id, class_type, payment_method) -> Tuple[bool, dict]:
        """Продажа билета. Возвращает (успех, {ticket_id, pnr, error})."""
        try:
            # Вызов процедуры через SQL
            query = """
            DECLARE @TicketID INT, @PNRCode CHAR(6), @ErrorMessage NVARCHAR(200)
            EXEC sp_SellTicket ?, ?, ?, ?, @TicketID OUTPUT, @PNRCode OUTPUT, @ErrorMessage OUTPUT
            SELECT @TicketID AS TicketID, @PNRCode AS PNRCode, @ErrorMessage AS ErrorMessage
            """
            params = (passenger_id, flight_id, class_type, payment_method)
            result = self.db.execute_query(query, params)
            if result:
                ticket_id = result[0][0]
                pnr = result[0][1]
                error_msg = result[0][2]
                if error_msg:
                    logger.warning(f"Ошибка продажи билета: {error_msg}")
                    return False, {'error': error_msg}
                logger.info(f"Билет продан: ID={ticket_id}, PNR={pnr}, пассажир={passenger_id}, рейс={flight_id}, класс={class_type}")
                return True, {'ticket_id': ticket_id, 'pnr': pnr}
            return False, {'error': 'Неизвестная ошибка'}
        except Exception as e:
            logger.error(f"Исключение при продаже билета: {e}")
            return False, {'error': str(e)}
        logger.info("Сервер: обработка запроса на продажу билета.")

    def return_ticket(self, ticket_id) -> Tuple[bool, dict]:
        """Возврат билета. Возвращает сумму возврата, штраф."""
        query = """
        DECLARE @ReturnAmount DECIMAL(10,2), @PenaltyAmount DECIMAL(10,2), @ErrorMessage NVARCHAR(200)
        EXEC sp_ReturnTicket ?, @ReturnAmount OUTPUT, @PenaltyAmount OUTPUT, @ErrorMessage OUTPUT
        SELECT @ReturnAmount AS ReturnAmount, @PenaltyAmount AS PenaltyAmount, @ErrorMessage AS ErrorMessage
        """
        result = self.db.execute_query(query, (ticket_id,))
        if result:
            err = result[0][2]
            if err:
                logger.warning(f"Ошибка возврата билета {ticket_id}: {err}")
                return False, {'error': err}
            logger.info(f"Билет {ticket_id} возвращён: сумма={result[0][0]}, штраф={result[0][1]}")
            return True, {'return_amount': result[0][0], 'penalty': result[0][1]}
        return False, {'error': 'Ошибка выполнения процедуры'}

    def get_active_tickets(self) -> List[Tuple]:
        query = """
        SELECT t.TicketID, t.PNRCode, p.LastName + ' ' + p.FirstName AS PassengerName,
               f.FlightNumber, dep.CityName + ' → ' + arr.CityName AS Route,
               f.DepartureDateTime, fs.SeatNumber, t.FinalPrice, fs.Class
        FROM Tickets t
        JOIN Passengers p ON t.PassengerID = p.PassengerID
        JOIN FlightSeats fs ON t.FlightSeatID = fs.FlightSeatID
        JOIN Flights f ON fs.FlightID = f.FlightID
        JOIN Routes r ON f.RouteID = r.RouteID
        JOIN Cities dep ON r.DepartureCityID = dep.CityID
        JOIN Cities arr ON r.ArrivalCityID = arr.CityID
        WHERE t.TicketStatus = 'Active' AND f.DepartureDateTime > GETDATE()
        ORDER BY f.DepartureDateTime
        """
        return self.db.execute_query(query)

    def get_journal(self, search_text: str = None) -> List[Tuple]:
        query = """
        SELECT t.PNRCode, p.LastName + ' ' + p.FirstName + ISNULL(' ' + p.MiddleName, '') AS Passenger,
               f.FlightNumber, dep.CityName + ' → ' + arr.CityName AS Route,
               f.DepartureDateTime, fs.SeatNumber, fs.Class, t.FinalPrice,
               t.SaleDateTime, t.TicketStatus
        FROM Tickets t
        JOIN Passengers p ON t.PassengerID = p.PassengerID
        JOIN FlightSeats fs ON t.FlightSeatID = fs.FlightSeatID
        JOIN Flights f ON fs.FlightID = f.FlightID
        JOIN Routes r ON f.RouteID = r.RouteID
        JOIN Cities dep ON r.DepartureCityID = dep.CityID
        JOIN Cities arr ON r.ArrivalCityID = arr.CityID
        ORDER BY t.SaleDateTime DESC
        """
        return self.db.execute_query(query)

    def calculate_price(self, flight_id, class_type) -> float:
        query = "SELECT dbo.ufn_CalculateTicketPrice(?, ?)"
        result = self.db.execute_query(query, (flight_id, class_type))
        return result[0][0] if result else 0.0