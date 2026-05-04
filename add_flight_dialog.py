# ui/dialogs/add_flight_dialog.py
import logging
from datetime import datetime, timedelta
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, QLineEdit,
    QComboBox, QDateEdit, QSpinBox, QPushButton, QMessageBox, QLabel
)
from PyQt6.QtCore import QDate, pyqtSignal
from services.flight_service import FlightService
from services.route_service import RouteService

logger = logging.getLogger(__name__)

class AddFlightDialog(QDialog):
    flight_added = pyqtSignal()

    def __init__(self, parent=None, flight_service: FlightService = None,
                 route_service: RouteService = None):
        super().__init__(parent)
        self.flight_service = flight_service
        self.route_service = route_service
        self.setWindowTitle("Добавление рейса")
        self.setModal(True)
        self.setMinimumWidth(500)
        self.setup_ui()
        self.load_data()

    def setup_ui(self):
        layout = QVBoxLayout()
        form = QFormLayout()

        self.flight_number = QLineEdit()
        self.flight_number.setPlaceholderText("SW109")
        form.addRow("Номер рейса *:", self.flight_number)

        self.route_combo = QComboBox()
        form.addRow("Маршрут *:", self.route_combo)

        self.aircraft_combo = QComboBox()
        form.addRow("Самолет *:", self.aircraft_combo)

        self.dep_date = QDateEdit()
        self.dep_date.setDate(QDate.currentDate().addDays(1))
        self.dep_date.setCalendarPopup(True)
        form.addRow("Дата вылета *:", self.dep_date)

        time_layout1 = QHBoxLayout()
        self.dep_hour = QSpinBox()
        self.dep_hour.setRange(0, 23); self.dep_hour.setValue(10)
        time_layout1.addWidget(self.dep_hour)
        time_layout1.addWidget(QLabel(":"))
        self.dep_min = QSpinBox()
        self.dep_min.setRange(0, 59); self.dep_min.setValue(0)
        time_layout1.addWidget(self.dep_min)
        time_layout1.addStretch()
        form.addRow("Время вылета *:", time_layout1)

        self.arr_date = QDateEdit()
        self.arr_date.setDate(QDate.currentDate().addDays(1))
        self.arr_date.setCalendarPopup(True)
        form.addRow("Дата прилета *:", self.arr_date)

        time_layout2 = QHBoxLayout()
        self.arr_hour = QSpinBox()
        self.arr_hour.setRange(0, 23); self.arr_hour.setValue(12)
        time_layout2.addWidget(self.arr_hour)
        time_layout2.addWidget(QLabel(":"))
        self.arr_min = QSpinBox()
        self.arr_min.setRange(0, 59); self.arr_min.setValue(30)
        time_layout2.addWidget(self.arr_min)
        time_layout2.addStretch()
        form.addRow("Время прилета *:", time_layout2)

        self.status_combo = QComboBox()
        self.status_combo.addItems(["Scheduled", "Delayed", "Cancelled"])
        form.addRow("Статус:", self.status_combo)

        self.gate_edit = QLineEdit()
        self.gate_edit.setPlaceholderText("A12")
        form.addRow("Выход (Gate):", self.gate_edit)

        layout.addLayout(form)

        bl = QHBoxLayout()
        save_btn = QPushButton("Добавить рейс")
        save_btn.clicked.connect(self.save)
        save_btn.setStyleSheet("background-color: #4CAF50; color: white; padding: 8px 16px; border: none; border-radius: 4px;")
        cancel_btn = QPushButton("Отмена")
        cancel_btn.clicked.connect(self.reject)
        bl.addWidget(save_btn)
        bl.addWidget(cancel_btn)
        layout.addLayout(bl)
        self.setLayout(layout)

    def load_data(self):
        # Маршруты
        routes = self.route_service.get_routes_for_combo()
        self.routes_data = {}
        for r in routes:
            rid, name = r
            self.routes_data[name] = rid
            self.route_combo.addItem(name)

        # Самолёты
        aircrafts = self.route_service.get_aircrafts()
        self.aircraft_data = {}
        for a in aircrafts:
            aid, model, tail = a[0], a[1], a[2]
            text = f"{model} ({tail})"
            self.aircraft_data[text] = aid
            self.aircraft_combo.addItem(text)

    def save(self):
        logger.info("Клиент: запрос на добавление рейса.")
        if not self.flight_number.text():
            QMessageBox.warning(self, "Ошибка", "Введите номер рейса")
            return
        rid = self.routes_data.get(self.route_combo.currentText())
        aid = self.aircraft_data.get(self.aircraft_combo.currentText())
        if not rid or not aid:
            QMessageBox.warning(self, "Ошибка", "Выберите маршрут и самолет")
            return


        dep = datetime.combine(self.dep_date.date().toPyDate(), datetime.min.time()) + \
              timedelta(hours=self.dep_hour.value(), minutes=self.dep_min.value())
        arr = datetime.combine(self.arr_date.date().toPyDate(), datetime.min.time()) + \
              timedelta(hours=self.arr_hour.value(), minutes=self.arr_min.value())
        if arr <= dep:
            QMessageBox.warning(self, "Ошибка", "Время прилёта должно быть позже вылета")
            return

        try:
            new_id = self.flight_service.add_flight(
                self.flight_number.text(), rid, aid, dep, arr,
                self.status_combo.currentText(), self.gate_edit.text() or None
            )
            QMessageBox.information(self, "Успех", f"Рейс {self.flight_number.text()} добавлен (ID={new_id}). Места сгенерированы.")
            self.flight_added.emit()
            self.accept()
        except Exception as e:
            logger.error(f"Ошибка при добавлении рейса: {e}")
            QMessageBox.critical(self, "Ошибка", str(e))