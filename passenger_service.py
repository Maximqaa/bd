# services/passenger_service.py
import logging
from typing import List, Tuple, Optional
from database.connection import Database

logger = logging.getLogger(__name__)

class PassengerService:
    def __init__(self, db: Database):
        self.db = db

    def add_passenger(self, last_name: str, first_name: str, middle_name: str,
                      passport_series: str, passport_number: str,
                      passport_issued: str, passport_date, birth_date,
                      email: str, phone: str) -> Tuple[int, str]:
        query = """
        INSERT INTO Passengers (
            LastName, FirstName, MiddleName, PassportSeries, PassportNumber,
            PassportIssuedBy, PassportIssueDate, BirthDate, Email, Phone
        ) OUTPUT INSERTED.PassengerID
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        params = (
            last_name, first_name, middle_name or None,
            passport_series, passport_number,
            passport_issued or None,
            passport_date if passport_date else None,
            birth_date, email or None, phone
        )
        try:
            self.db.cursor.execute(query, params)
            new_id = self.db.cursor.fetchone()[0]
            self.db.connection.commit()
            full_name = f"{last_name} {first_name}"
            logger.info(f"Пассажир добавлен: ID={new_id}, {full_name}, паспорт {passport_series} {passport_number}")
            return new_id, full_name
        except Exception as e:
            logger.error(f"Ошибка добавления пассажира: {e}")
            self.db.connection.rollback()
            raise

    def update_passenger(self, passenger_id: int, last_name: str, first_name: str,
                         middle_name: str, passport_series: str, passport_number: str,
                         passport_issued: str, passport_date, birth_date,
                         email: str, phone: str) -> bool:
        query = """
        UPDATE Passengers SET
            LastName = ?, FirstName = ?, MiddleName = ?,
            PassportSeries = ?, PassportNumber = ?,
            PassportIssuedBy = ?, PassportIssueDate = ?,
            BirthDate = ?, Email = ?, Phone = ?
        WHERE PassengerID = ?
        """
        params = (
            last_name, first_name, middle_name or None,
            passport_series, passport_number,
            passport_issued or None,
            passport_date if passport_date else None,
            birth_date, email or None, phone,
            passenger_id
        )
        try:
            self.db.cursor.execute(query, params)
            self.db.connection.commit()
            logger.info(f"Пассажир ID={passenger_id} обновлён")
            return True
        except Exception as e:
            logger.error(f"Ошибка обновления пассажира {passenger_id}: {e}")
            self.db.connection.rollback()
            return False
        logger.info("Сервер: обновление данных пассажира.")

    def get_all_passengers(self) -> List[Tuple]:
        """Возвращает всех пассажиров. Первое поле – PassengerID."""
        query = """
        SELECT 
            PassengerID,
            LastName, FirstName, ISNULL(MiddleName, ''),
            PassportSeries + ' ' + PassportNumber, BirthDate, Phone, Email, BonusMiles
        FROM Passengers ORDER BY LastName, FirstName
        """
        return self.db.execute_query(query)

    def get_passenger_by_id(self, passenger_id: int) -> Optional[Tuple]:
        query = """
        SELECT LastName, FirstName, MiddleName, PassportSeries, PassportNumber,
               PassportIssuedBy, PassportIssueDate, BirthDate, Email, Phone, BonusMiles
        FROM Passengers WHERE PassengerID = ?
        """
        rows = self.db.execute_query(query, (passenger_id,))
        return rows[0] if rows else None

    def check_passport_unique(self, series: str, number: str, exclude_id: int = None) -> bool:
        query = "SELECT COUNT(*) FROM Passengers WHERE PassportSeries = ? AND PassportNumber = ?"
        params = [series, number]
        if exclude_id:
            query += " AND PassengerID != ?"
            params.append(exclude_id)
        rows = self.db.execute_query(query, tuple(params))
        return rows[0][0] == 0

    def get_passengers_for_combo(self) -> List[Tuple]:
        query = """
        SELECT PassengerID, 
               LastName + ' ' + FirstName + ISNULL(' ' + MiddleName, '') AS FullName,
               PassportSeries + ' ' + PassportNumber AS Passport
        FROM Passengers ORDER BY LastName, FirstName
        """
        return self.db.execute_query(query)

    def delete_passenger(self, passenger_id: int) -> Tuple[bool, str]:
        """Удаляет пассажира, если нет связанных билетов."""
        # Проверка наличия билетов
        check_query = "SELECT COUNT(*) FROM Tickets WHERE PassengerID = ?"
        cnt = self.db.execute_query(check_query, (passenger_id,))[0][0]
        if cnt > 0:
            return False, f"Невозможно удалить пассажира: есть {cnt} билет(ов). Сначала удалите или верните билеты."
        try:
            self.db.execute_non_query("DELETE FROM Passengers WHERE PassengerID = ?", (passenger_id,))
            logger.info(f"Пассажир ID={passenger_id} удалён")
            return True, ""
        except Exception as e:
            logger.error(f"Ошибка удаления пассажира {passenger_id}: {e}")
            return False, str(e)
        logger.info("Сервер: удаление пассажира.")