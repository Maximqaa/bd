# ui/dialogs/add_city_dialog.py
import logging
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QFormLayout, QLineEdit, QComboBox, QPushButton, QMessageBox, QHBoxLayout
)
from PyQt6.QtCore import pyqtSignal
from services.route_service import RouteService

logger = logging.getLogger(__name__)

class AddCityDialog(QDialog):
    city_added = pyqtSignal()

    def __init__(self, parent=None, route_service: RouteService = None):
        super().__init__(parent)
        self.service = route_service
        self.setWindowTitle("Добавление города")
        self.setModal(True)
        self.setMinimumWidth(400)
        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout()
        form = QFormLayout()
        self.city_name = QLineEdit()
        self.city_name.setPlaceholderText("Москва")
        form.addRow("Название *:", self.city_name)
        self.iata = QLineEdit()
        self.iata.setPlaceholderText("SVO")
        self.iata.setMaxLength(3)
        form.addRow("Код IATA *:", self.iata)
        self.country = QLineEdit()
        self.country.setPlaceholderText("Россия")
        form.addRow("Страна *:", self.country)
        self.timezone = QComboBox()
        self.timezone.addItems(["UTC+2", "UTC+3", "UTC+4", "UTC+5", "UTC+6", "UTC+7", "UTC+8", "UTC+9", "UTC+10"])
        self.timezone.setCurrentText("UTC+3")
        form.addRow("Часовой пояс:", self.timezone)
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

    def save(self):
        if not self.city_name.text() or len(self.iata.text()) != 3 or not self.country.text():
            QMessageBox.warning(self, "Ошибка", "Заполните все обязательные поля (IATA 3 символа)")
            return
        logger.info("Клиент: запрос на добавление города.")
        success = self.service.add_city(self.city_name.text(), self.iata.text(), self.country.text(), self.timezone.currentText())
        if success:
            QMessageBox.information(self, "Успех", f"Город {self.city_name.text()} добавлен")
            self.city_added.emit()
            self.accept()
        else:
            QMessageBox.critical(self, "Ошибка", "Не удалось добавить город")