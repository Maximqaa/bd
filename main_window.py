# ui/main_window.py
import logging
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QTabWidget,
    QTableView, QPushButton, QLineEdit, QLabel, QHeaderView,
    QMessageBox, QToolBar, QStatusBar, QComboBox, QApplication
)
from PyQt6.QtCore import Qt, QTimer, QDate
from PyQt6.QtGui import QAction
from database.connection import Database
from services.passenger_service import PassengerService
from services.ticket_service import TicketService
from services.flight_service import FlightService
from services.route_service import RouteService
from services.report_service import ReportService
from models.table_model import TableModel
from ui.dialogs.add_passenger_dialog import AddPassengerDialog
from ui.dialogs.edit_passenger_dialog import EditPassengerDialog
from ui.dialogs.sell_ticket_dialog import SellTicketDialog
from ui.dialogs.return_ticket_dialog import ReturnTicketDialog
from ui.dialogs.add_city_dialog import AddCityDialog
from ui.dialogs.add_aircraft_dialog import AddAircraftDialog
from ui.dialogs.add_route_dialog import AddRouteDialog
from ui.dialogs.add_flight_dialog import AddFlightDialog
from ui.dialogs.flight_manifest_dialog import FlightManifestDialog
from reports.reports_dialog import ReportsDialog
import config

logger = logging.getLogger(__name__)

class MainWindow(QMainWindow):
    def __init__(self, db: Database, passenger_service: PassengerService,
                 ticket_service: TicketService, flight_service: FlightService,
                 route_service: RouteService, report_service: ReportService):
        super().__init__()
        self.db = db
        self.passenger_service = passenger_service
        self.ticket_service = ticket_service
        self.flight_service = flight_service
        self.route_service = route_service
        self.report_service = report_service

        self.setWindowTitle(f"{config.APP_NAME} v{config.VERSION}")
        self.setMinimumSize(1200, 700)
        self.setup_ui()
        self.setup_menu()
        self.setup_toolbar()
        self.setup_statusbar()
        QTimer.singleShot(100, self.load_journal)
        logger.info("Клиент: главное окно запущено и готово к работе.")
        logger.info("Клиент: интерфейс главного окна загружен, ожидание действий пользователя.")

    # ------------------ UI setup ------------------
    def setup_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)

        self.tab_widget = QTabWidget()
        layout.addWidget(self.tab_widget)

        self.setup_journal_tab()
        self.setup_flights_tab()
        self.setup_directories_tab()

    def setup_menu(self):
        menubar = self.menuBar()
        file_menu = menubar.addMenu("&Файл")
        file_menu.addAction("Подключиться к БД", self.reconnect_db)
        file_menu.addSeparator()
        file_menu.addAction("Выход", self.close)

        ops_menu = menubar.addMenu("&Операции")
        ops_menu.addAction("Продажа билета", self.open_sell_ticket)
        ops_menu.addAction("Возврат билета", self.open_return_ticket)
        ops_menu.addSeparator()
        ops_menu.addAction("Полетный лист", self.open_manifest)

        rep_menu = menubar.addMenu("&Отчеты")
        rep_menu.addAction("Отчет о продажах", self.open_reports)

        help_menu = menubar.addMenu("&Справка")
        help_menu.addAction("О программе", self.show_about)

    def setup_toolbar(self):
        toolbar = QToolBar("Основные операции")
        self.addToolBar(toolbar)
        toolbar.addAction("💰 Продажа", self.open_sell_ticket)
        toolbar.addAction("↩️ Возврат", self.open_return_ticket)
        toolbar.addSeparator()
        toolbar.addAction("📊 Отчеты", self.open_reports)
        toolbar.addAction("🔄 Обновить", self.refresh_current_tab)

    def setup_statusbar(self):
        self.statusbar = QStatusBar()
        self.setStatusBar(self.statusbar)
        self.statusbar.showMessage("Готов к работе")
        self.db_status_label = QLabel("🟢 БД подключена")
        self.statusbar.addPermanentWidget(self.db_status_label)

    # ------------------ Tabs ------------------

    def _route_dir_widget(self):
        """Виджет справочника маршрутов"""
        w = QWidget()
        l = QVBoxLayout(w)
        hl = QHBoxLayout()
        hl.addWidget(QPushButton("➕ Добавить маршрут", clicked=self.add_route))
        hl.addStretch()
        hl.addWidget(QPushButton("Обновить", clicked=self.load_routes))
        l.addLayout(hl)

        self.routes_table = QTableView()
        self.routes_table.setAlternatingRowColors(True)
        self.routes_table.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
        l.addWidget(self.routes_table)
        return w

    def setup_journal_tab(self):
        w = QWidget()
        l = QVBoxLayout(w)
        search_l = QHBoxLayout()
        search_l.addWidget(QLabel("🔍 Поиск:"))
        self.journal_search = QLineEdit()
        self.journal_search.setPlaceholderText("PNR, ФИО или рейс")
        self.journal_search.textChanged.connect(self.filter_journal)
        search_l.addWidget(self.journal_search)
        btn = QPushButton("Обновить")
        btn.clicked.connect(self.load_journal)
        search_l.addWidget(btn)
        sell_btn = QPushButton("💰 Продать билет")
        sell_btn.clicked.connect(self.open_sell_ticket)
        sell_btn.setStyleSheet("background-color: #4CAF50; color: white; padding: 5px 10px;")
        search_l.addWidget(sell_btn)
        l.addLayout(search_l)

        self.journal_table = QTableView()
        self.journal_table.setAlternatingRowColors(True)
        self.journal_table.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
        self.journal_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        l.addWidget(self.journal_table)
        self.tab_widget.addTab(w, "📋 Журнал продаж")

    def setup_flights_tab(self):
        w = QWidget()
        l = QVBoxLayout(w)
        fl = QHBoxLayout()
        fl.addWidget(QLabel("Статус:"))
        self.flight_status_filter = QComboBox()
        self.flight_status_filter.addItems(["Все рейсы", "Scheduled", "Delayed", "Departed", "Arrived", "Cancelled"])
        self.flight_status_filter.currentTextChanged.connect(self.load_flights)
        fl.addWidget(self.flight_status_filter)

        add_btn = QPushButton("➕ Добавить рейс")
        add_btn.clicked.connect(self.add_flight)
        add_btn.setStyleSheet("background-color: #2196F3; color: white; padding: 6px 12px; border: none; border-radius: 4px; font-weight: bold;")
        fl.addWidget(add_btn)

        cancel_btn = QPushButton("❌ Отменить рейс")
        cancel_btn.clicked.connect(self.cancel_flight)
        cancel_btn.setStyleSheet("background-color: #f44336; color: white; padding: 6px 12px; border: none; border-radius: 4px; font-weight: bold;")
        fl.addWidget(cancel_btn)

        fl.addStretch()
        refresh_btn = QPushButton("🔄 Обновить")
        refresh_btn.clicked.connect(self.load_flights)
        fl.addWidget(refresh_btn)
        l.addLayout(fl)

        self.flights_table = QTableView()
        self.flights_table.setAlternatingRowColors(True)
        self.flights_table.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
        l.addWidget(self.flights_table)
        self.tab_widget.addTab(w, "✈️ Рейсы")

    def setup_directories_tab(self):
        w = QWidget()
        l = QVBoxLayout(w)
        tabs = QTabWidget()
        tabs.addTab(self._passenger_dir_widget(), "👤 Пассажиры")
        tabs.addTab(self._city_dir_widget(), "🏙️ Города")
        tabs.addTab(self._aircraft_dir_widget(), "🛩️ Самолеты")
        l.addWidget(tabs)
        self.tab_widget.addTab(w, "📚 Справочники")

    def _passenger_dir_widget(self):
        w = QWidget()
        l = QVBoxLayout(w)
        hl = QHBoxLayout()
        hl.addWidget(QPushButton("➕ Добавить", clicked=self.open_add_passenger))
        hl.addWidget(QPushButton("✏️ Редактировать", clicked=self.edit_passenger))
        # НОВАЯ КНОПКА УДАЛЕНИЯ
        del_btn = QPushButton("🗑️ Удалить")
        del_btn.clicked.connect(self.delete_passenger)
        del_btn.setStyleSheet("background-color: #f44336; color: white; padding: 6px 12px; border: none; border-radius: 4px;")
        hl.addWidget(del_btn)
        hl.addStretch()
        self.pass_search = QLineEdit()
        self.pass_search.setPlaceholderText("Поиск по ФИО...")
        self.pass_search.textChanged.connect(self.filter_passengers)
        hl.addWidget(self.pass_search)
        hl.addWidget(QPushButton("Обновить", clicked=self.load_passengers))
        l.addLayout(hl)
        self.passengers_table = QTableView()
        self.passengers_table.setAlternatingRowColors(True)
        self.passengers_table.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
        l.addWidget(self.passengers_table)
        return w

    def _city_dir_widget(self):
        w = QWidget()
        l = QVBoxLayout(w)
        hl = QHBoxLayout()
        hl.addWidget(QPushButton("➕ Добавить город", clicked=self.add_city))
        hl.addStretch()
        hl.addWidget(QPushButton("Обновить", clicked=self.load_cities))
        l.addLayout(hl)
        self.cities_table = QTableView()
        self.cities_table.setAlternatingRowColors(True)
        l.addWidget(self.cities_table)
        return w

    def _aircraft_dir_widget(self):
        w = QWidget()
        l = QVBoxLayout(w)
        hl = QHBoxLayout()
        hl.addWidget(QPushButton("➕ Добавить самолет", clicked=self.add_aircraft))
        hl.addStretch()
        hl.addWidget(QPushButton("Обновить", clicked=self.load_aircrafts))
        l.addLayout(hl)
        self.aircraft_table = QTableView()
        self.aircraft_table.setAlternatingRowColors(True)
        l.addWidget(self.aircraft_table)
        return w

    # ------------------ Data loading ------------------
    def load_journal(self):
        data = self.ticket_service.get_journal()
        headers = ["PNR", "Пассажир", "Рейс", "Маршрут", "Вылет", "Место", "Класс", "Цена", "Дата продажи", "Статус"]
        model = TableModel([list(row) for row in data], headers)
        self.journal_table.setModel(model)
        self.all_journal_data = data
        self.statusbar.showMessage(f"Загружено {len(data)} записей журнала")
        logger.info("Журнал продаж загружен")

    def filter_journal(self, text: str):
        if not hasattr(self, 'all_journal_data'):
            return
        text = text.lower()
        filtered = [row for row in self.all_journal_data
                    if text in str(row[0]).lower() or text in str(row[1]).lower() or text in str(row[2]).lower()]
        headers = ["PNR", "Пассажир", "Рейс", "Маршрут", "Вылет", "Место", "Класс", "Цена", "Дата продажи", "Статус"]
        model = TableModel([list(row) for row in filtered], headers)
        self.journal_table.setModel(model)

    def load_flights(self):
        status = self.flight_status_filter.currentText()
        data = self.flight_service.get_flights(status)
        headers = ["Рейс", "Откуда", "Куда", "Вылет", "Прилет", "Самолет", "Статус", "Свободно", "Всего"]
        if data:
            self.flight_ids = [row[0] for row in data]
            display_data = [row[1:] for row in data]
        else:
            self.flight_ids = []
            display_data = []
        model = TableModel(display_data, headers)
        self.flights_table.setModel(model)
        logger.info("Список рейсов загружен")

    def load_passengers(self):
        data = self.passenger_service.get_all_passengers()  # (ID, LastName, FirstName, MiddleName, Passport, BirthDate, Phone, Email, Miles)
        headers = ["Фамилия", "Имя", "Отчество", "Паспорт", "Дата рождения", "Телефон", "Email", "Мили"]
        if data:
            self.passenger_ids = [row[0] for row in data]
            self.all_passengers_full = data  # сохраняем полные данные для фильтрации
            display_data = [row[1:] for row in data]
        else:
            self.passenger_ids = []
            self.all_passengers_full = []
            display_data = []
        model = TableModel(display_data, headers)
        self.passengers_table.setModel(model)

    def filter_passengers(self, text: str):
        if not hasattr(self, 'all_passengers_full'):
            return
        text = text.lower()
        if not text:
            filtered = self.all_passengers_full
        else:
            filtered = [row for row in self.all_passengers_full
                        if text in f"{row[1]} {row[2]}".lower()]  # LastName + FirstName
        self.passenger_ids = [row[0] for row in filtered]
        display_data = [row[1:] for row in filtered]
        headers = ["Фамилия", "Имя", "Отчество", "Паспорт", "Дата рождения", "Телефон", "Email", "Мили"]
        model = TableModel(display_data, headers)
        self.passengers_table.setModel(model)

    def load_cities(self):
        data = self.route_service.get_cities_for_display()
        headers = ["Город", "Код IATA", "Страна", "Часовой пояс"]
        model = TableModel([list(row) for row in data], headers)
        self.cities_table.setModel(model)

    def load_aircrafts(self):
        data = self.route_service.get_aircrafts()
        if data:
            display_data = [row[1:] for row in data]
            headers = ["Модель", "Борт.номер", "Всего мест", "Бизнес", "Эконом"]
        else:
            display_data = []
            headers = []
        model = TableModel(display_data, headers)
        self.aircraft_table.setModel(model)

    # ------------------ Диалоги и операции ------------------
    def open_sell_ticket(self):
        dlg = SellTicketDialog(self, self.ticket_service, self.passenger_service, self.flight_service)
        if dlg.exec():
            self.load_journal()
            self.load_flights()

    def open_return_ticket(self):
        dlg = ReturnTicketDialog(self, self.ticket_service)
        if dlg.exec():
            self.load_journal()
            self.load_flights()

    def open_manifest(self):
        dlg = FlightManifestDialog(self, self.flight_service)
        dlg.exec()

    def open_reports(self):
        dlg = ReportsDialog(self, self.report_service)
        dlg.exec()

    def open_add_passenger(self):
        dlg = AddPassengerDialog(self, self.passenger_service)
        if dlg.exec():
            self.load_passengers()

    def edit_passenger(self):
        sel = self.passengers_table.selectionModel()
        if not sel.hasSelection():
            QMessageBox.information(self, "Информация", "Выберите пассажира для редактирования")
            return
        row = sel.selectedRows()[0].row()
        if row < 0 or row >= len(self.passenger_ids):
            return
        pid = self.passenger_ids[row]
        dlg = EditPassengerDialog(pid, self.passenger_service, self)
        if dlg.exec():
            self.load_passengers()

    def delete_passenger(self):
        """Удаление выбранного пассажира."""
        sel = self.passengers_table.selectionModel()
        if not sel.hasSelection():
            QMessageBox.information(self, "Информация", "Выберите пассажира для удаления")
            return
        row = sel.selectedRows()[0].row()
        if row < 0 or row >= len(self.passenger_ids):
            return
        pid = self.passenger_ids[row]
        model = self.passengers_table.model()
        last_name = model.data(model.index(row, 0))
        first_name = model.data(model.index(row, 1))
        full_name = f"{last_name} {first_name}"

        reply = QMessageBox.question(self, "Подтверждение",
                                     f"Удалить пассажира {full_name}?\n"
                                     "Если у пассажира есть билеты, удаление будет невозможно.",
                                     QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes:
            logger.info("Клиент: запрос на удаление пассажира.")
            success, msg = self.passenger_service.delete_passenger(pid)
            if success:
                QMessageBox.information(self, "Успех", f"Пассажир {full_name} удалён")
                self.load_passengers()
            else:
                QMessageBox.critical(self, "Ошибка", msg)

    def add_city(self):
        dlg = AddCityDialog(self, self.route_service)
        if dlg.exec():
            self.load_cities()

    def add_aircraft(self):
        dlg = AddAircraftDialog(self, self.route_service)
        if dlg.exec():
            self.load_aircrafts()

    def add_flight(self):
        dlg = AddFlightDialog(self, self.flight_service, self.route_service)
        if dlg.exec():
            self.load_flights()

    def cancel_flight(self):
        selection = self.flights_table.selectionModel()
        if not selection.hasSelection():
            QMessageBox.warning(self, "Ошибка", "Выберите рейс для отмены")
            return
        row = selection.selectedRows()[0].row()
        if row < 0 or row >= len(self.flight_ids):
            return
        flight_id = self.flight_ids[row]
        model = self.flights_table.model()
        flight_number = model.data(model.index(row, 0))
        reply = QMessageBox.question(
            self, "Подтверждение",
            f"Отменить рейс {flight_number}?\nСтатус изменится на 'Cancelled'.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            if self.flight_service.cancel_flight(flight_id):
                QMessageBox.information(self, "Успех", f"Рейс {flight_number} отменён")
                self.load_flights()
            else:
                QMessageBox.critical(self, "Ошибка", "Не удалось отменить рейс")

    def refresh_current_tab(self):
        idx = self.tab_widget.currentIndex()
        if idx == 0:
            self.load_journal()
        elif idx == 1:
            self.load_flights()
        elif idx == 2:
            self.load_passengers()
            self.load_cities()
            self.load_aircrafts()

    def reconnect_db(self):
        self.db.disconnect()
        if self.db.connect():
            self.db_status_label.setText("🟢 БД подключена")
            self.statusbar.showMessage("Подключение восстановлено")
            self.refresh_current_tab()
        else:
            self.db_status_label.setText("🔴 БД не подключена")
            self.statusbar.showMessage("Ошибка подключения")

    def show_about(self):
        QMessageBox.about(self, "О программе",
                          f"<b>{config.APP_NAME}</b><br><br>Версия: {config.VERSION}<br>"
                          "Система продажи авиабилетов<br>© 2026 SkyWay Airlines")

    def closeEvent(self, event):
        self.db.disconnect()
        event.accept()