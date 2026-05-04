# main.py
import sys
from PyQt6.QtWidgets import QApplication, QDialog
from PyQt6.QtCore import Qt
from logger import setup_logging
import logging
from database.connection import Database
from services.passenger_service import PassengerService
from services.ticket_service import TicketService
from services.flight_service import FlightService
from services.route_service import RouteService
from services.report_service import ReportService
from ui.main_window import MainWindow
from services.auth_service import AuthService
from ui.dialogs.login_dialog import LoginDialog

def main():
    setup_logging()
    logger = logging.getLogger(__name__)

    app = QApplication(sys.argv)
    app.setStyle('Fusion')
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )

    logger.info("=== Запуск клиент-серверной системы продажи билетов ===")
    logger.info("Клиент: подключение к серверу базы данных...")

    db = Database()
    if not db.connect():
        logger.critical("Клиент: не удалось подключиться к серверу БД. Завершение работы.")
        sys.exit(1)

    logger.info("Сервер: подключение к БД установлено, сервисы запущены.")

    passenger_service = PassengerService(db)
    ticket_service = TicketService(db)
    flight_service = FlightService(db)
    route_service = RouteService(db)
    report_service = ReportService(db)
    auth_service = AuthService(db)

    login_dlg = LoginDialog(auth_service)
    if login_dlg.exec() != QDialog.DialogCode.Accepted:
        logger.info("Вход отменён пользователем")
        sys.exit(0)

    window = MainWindow(
        db, passenger_service, ticket_service,
        flight_service, route_service, report_service
    )
    window.show()
    logger.info("Клиент: главное окно открыто, готов к работе.")
    sys.exit(app.exec())


if __name__ == '__main__':
    main()