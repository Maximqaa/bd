# ui/dialogs/sell_ticket_dialog.py
import logging
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QComboBox, QLabel, QPushButton, QMessageBox
)
from PyQt6.QtCore import Qt, pyqtSignal
from services.ticket_service import TicketService
from services.passenger_service import PassengerService
from services.flight_service import FlightService

logger = logging.getLogger(__name__)

class SellTicketDialog(QDialog):
    def __init__(self, parent=None, ticket_service: TicketService = None,
                 passenger_service: PassengerService = None,
                 flight_service: FlightService = None):
        super().__init__(parent)
        self.ticket_service = ticket_service
        self.passenger_service = passenger_service
        self.flight_service = flight_service
        self.setWindowTitle("Продажа билета")
        self.setModal(True)
        self.setMinimumWidth(600)
        self.setMinimumHeight(500)
        self.setup_ui()
        self.load_data()

    def setup_ui(self):
        layout = QVBoxLayout()
        # Выбор рейса
        fl = QHBoxLayout()
        fl.addWidget(QLabel("Рейс:"))
        self.flight_combo = QComboBox()
        self.flight_combo.currentIndexChanged.connect(self.on_flight_changed)
        fl.addWidget(self.flight_combo)
        layout.addLayout(fl)

        self.flight_info_label = QLabel()
        self.flight_info_label.setStyleSheet("background-color: #f0f0f0; padding: 10px; border-radius: 5px;")
        self.flight_info_label.setWordWrap(True)
        layout.addWidget(self.flight_info_label)

        # Выбор пассажира
        pl = QHBoxLayout()
        pl.addWidget(QLabel("Пассажир:"))
        self.passenger_combo = QComboBox()
        pl.addWidget(self.passenger_combo, 1)
        add_btn = QPushButton("➕ Новый")
        add_btn.clicked.connect(self.add_new_passenger)
        pl.addWidget(add_btn)
        layout.addLayout(pl)

        # Класс
        cl = QHBoxLayout()
        cl.addWidget(QLabel("Класс:"))
        self.class_combo = QComboBox()
        self.class_combo.addItems(["Economy", "Business"])
        self.class_combo.currentIndexChanged.connect(self.on_class_changed)
        cl.addWidget(self.class_combo)
        cl.addStretch()
        layout.addLayout(cl)

        self.price_label = QLabel()
        self.price_label.setStyleSheet("font-size: 14pt; font-weight: bold; color: #2196F3;")
        layout.addWidget(self.price_label)

        # Оплата
        payl = QHBoxLayout()
        payl.addWidget(QLabel("Способ оплаты:"))
        self.payment_combo = QComboBox()
        self.payment_combo.addItems(["Card", "Cash", "Online"])
        payl.addWidget(self.payment_combo)
        payl.addStretch()
        layout.addLayout(payl)

        layout.addStretch()
        bl = QHBoxLayout()
        sell_btn = QPushButton("Продать билет")
        sell_btn.clicked.connect(self.sell)
        sell_btn.setStyleSheet("background-color: #2196F3; color: white; padding: 10px 20px; border: none; border-radius: 4px; font-weight: bold;")
        cancel_btn = QPushButton("Отмена")
        cancel_btn.clicked.connect(self.reject)
        bl.addWidget(sell_btn)
        bl.addWidget(cancel_btn)
        layout.addLayout(bl)
        self.setLayout(layout)

    def load_data(self):
        # Загрузка рейсов
        flights = self.flight_service.get_flights_for_selection()
        self.flight_data = {}
        for f in flights:
            fid, fnum, route, dep = f
            text = f"{fnum} - {route} ({dep.strftime('%d.%m.%Y %H:%M')})"
            self.flight_data[text] = fid
            self.flight_combo.addItem(text)

        # Загрузка пассажиров
        self.update_passenger_combo()

    def update_passenger_combo(self):
        self.passenger_combo.clear()
        passengers = self.passenger_service.get_passengers_for_combo()
        self.passenger_data = {}
        for p in passengers:
            pid, name, passp = p
            text = f"{name} ({passp})"
            self.passenger_data[text] = pid
            self.passenger_combo.addItem(text)

    def on_flight_changed(self):
        self.update_flight_info()
        self.update_price()

    def on_class_changed(self):
        self.update_price()

    def update_flight_info(self):
        fid = self.get_flight_id()
        if not fid:
            return
        info = self.flight_service.get_flight_info(fid)
        if info:
            html = (f"<b>Рейс {info[0]}</b><br>"
                    f"Маршрут: {info[1]} → {info[2]}<br>"
                    f"Вылет: {info[3].strftime('%d.%m.%Y %H:%M')}<br>"
                    f"Прилет: {info[4].strftime('%d.%m.%Y %H:%M')}<br>"
                    f"Самолет: {info[5]}<br>"
                    f"Свободных мест: {info[6]} (Эконом: {info[7]}, Бизнес: {info[8]})")
            self.flight_info_label.setText(html)

    def update_price(self):
        fid = self.get_flight_id()
        if not fid:
            return
        price = self.ticket_service.calculate_price(fid, self.class_combo.currentText())
        self.price_label.setText(f"Стоимость билета: {price:,.2f} ₽")

    def get_flight_id(self):
        return self.flight_data.get(self.flight_combo.currentText())

    def get_passenger_id(self):
        return self.passenger_data.get(self.passenger_combo.currentText())

    def add_new_passenger(self):
        from ui.dialogs.add_passenger_dialog import AddPassengerDialog
        dlg = AddPassengerDialog(self, self.passenger_service)
        if dlg.exec():
            self.update_passenger_combo()
            # выбор последнего добавленного
            self.passenger_combo.setCurrentIndex(self.passenger_combo.count() - 1)

    def sell(self):
        fid = self.get_flight_id()
        pid = self.get_passenger_id()
        if not fid or not pid:
            QMessageBox.warning(self, "Ошибка", "Выберите рейс и пассажира")
            return
        logger.info("Клиент: отправка запроса на продажу билета.")
        success, result = self.ticket_service.sell_ticket(pid, fid, self.class_combo.currentText(), self.payment_combo.currentText())
        if success:
            QMessageBox.information(self, "Успех",
                                    f"Билет продан!\nPNR: {result.get('pnr')}\nНомер билета: {result.get('ticket_id')}")
            self.accept()
        else:
            QMessageBox.critical(self, "Ошибка", result.get('error', 'Неизвестная ошибка'))