# ui/dialogs/add_route_dialog.py
import logging
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QFormLayout, QComboBox, QSpinBox, QDoubleSpinBox, QPushButton, QMessageBox, QHBoxLayout
)
from PyQt6.QtCore import pyqtSignal
from services.route_service import RouteService

logger = logging.getLogger(__name__)

class AddRouteDialog(QDialog):
    route_added = pyqtSignal()

    def __init__(self, parent=None, route_service: RouteService = None):
        super().__init__(parent)
        self.service = route_service
        self.setWindowTitle("Добавление маршрута")
        self.setModal(True)
        self.setMinimumWidth(450)
        self.setup_ui()
        self.load_cities()

    def setup_ui(self):
        layout = QVBoxLayout()
        form = QFormLayout()
        self.dep_city = QComboBox()
        form.addRow("Город отправления *:", self.dep_city)
        self.arr_city = QComboBox()
        form.addRow("Город прибытия *:", self.arr_city)
        self.distance = QSpinBox()
        self.distance.setRange(100, 20000)
        self.distance.setValue(1000)
        self.distance.setSuffix(" км")
        form.addRow("Расстояние *:", self.distance)
        self.eco_price = QDoubleSpinBox()
        self.eco_price.setRange(1000, 100000)
        self.eco_price.setValue(5000)
        self.eco_price.setSuffix(" ₽")
        form.addRow("Базовая цена эконом *:", self.eco_price)
        self.bus_price = QDoubleSpinBox()
        self.bus_price.setRange(2000, 200000)
        self.bus_price.setValue(15000)
        self.bus_price.setSuffix(" ₽")
        form.addRow("Базовая цена бизнес *:", self.bus_price)
        layout.addLayout(form)

        bl = QHBoxLayout()
        save_btn = QPushButton("Добавить")
        save_btn.clicked.connect(self.save)
        save_btn.setStyleSheet("background-color: #4CAF50; color: white; padding: 8px 16px; border: none; border-radius: 4px;")
        cancel_btn = QPushButton("Отмена")
        cancel_btn.clicked.connect(self.reject)
        bl.addWidget(save_btn)
        bl.addWidget(cancel_btn)
        layout.addLayout(bl)
        self.setLayout(layout)

    def load_cities(self):
        cities = self.service.get_cities()
        self.city_ids = {}
        for c in cities:
            cid, name, iata = c
            text = f"{name} ({iata})"
            self.city_ids[text] = cid
            self.dep_city.addItem(text)
            self.arr_city.addItem(text)

    def save(self):
        dep_id = self.city_ids.get(self.dep_city.currentText())
        arr_id = self.city_ids.get(self.arr_city.currentText())
        if not dep_id or not arr_id or dep_id == arr_id:
            QMessageBox.warning(self, "Ошибка", "Выберите разные города")
            return
        logger.info("Клиент: запрос на добавление маршрута.")
        success = self.service.add_route(dep_id, arr_id,
                                         self.distance.value(),
                                         self.eco_price.value(),
                                         self.bus_price.value())
        if success:
            QMessageBox.information(self, "Успех", "Маршрут добавлен")
            self.route_added.emit()
            self.accept()
        else:
            QMessageBox.critical(self, "Ошибка", "Не удалось добавить маршрут")