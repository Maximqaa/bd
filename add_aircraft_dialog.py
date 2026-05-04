# ui/dialogs/add_aircraft_dialog.py
import logging
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QFormLayout, QLineEdit, QSpinBox, QLabel, QPushButton, QMessageBox, QHBoxLayout
)
from PyQt6.QtCore import pyqtSignal
from services.route_service import RouteService

logger = logging.getLogger(__name__)

class AddAircraftDialog(QDialog):
    aircraft_added = pyqtSignal()

    def __init__(self, parent=None, route_service: RouteService = None):
        super().__init__(parent)
        self.service = route_service
        self.setWindowTitle("Добавление самолета")
        self.setModal(True)
        self.setMinimumWidth(400)
        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout()
        form = QFormLayout()
        self.model_edit = QLineEdit()
        self.model_edit.setPlaceholderText("Boeing 737-800")
        form.addRow("Модель *:", self.model_edit)
        self.tail_edit = QLineEdit()
        self.tail_edit.setPlaceholderText("RA-73123")
        form.addRow("Бортовой номер *:", self.tail_edit)
        self.total_spin = QSpinBox()
        self.total_spin.setRange(50, 500)
        self.total_spin.setValue(180)
        self.total_spin.valueChanged.connect(self.update_sum)
        form.addRow("Всего мест *:", self.total_spin)
        self.business_spin = QSpinBox()
        self.business_spin.setRange(0, 100)
        self.business_spin.setValue(12)
        self.business_spin.valueChanged.connect(self.update_sum)
        form.addRow("Мест бизнес-класса:", self.business_spin)
        self.economy_spin = QSpinBox()
        self.economy_spin.setRange(0, 500)
        self.economy_spin.setValue(168)
        self.economy_spin.valueChanged.connect(self.update_sum)
        form.addRow("Мест эконом-класса:", self.economy_spin)
        self.sum_label = QLabel()
        form.addRow("", self.sum_label)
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
        self.update_sum()

    def update_sum(self):
        total = self.business_spin.value() + self.economy_spin.value()
        required = self.total_spin.value()
        if total == required:
            self.sum_label.setText(f"✓ Сумма мест: {total}")
            self.sum_label.setStyleSheet("color: green;")
        else:
            self.sum_label.setText(f"⚠ Сумма мест: {total} (должно быть {required})")
            self.sum_label.setStyleSheet("color: red;")

    def save(self):
        if not self.model_edit.text() or not self.tail_edit.text():
            QMessageBox.warning(self, "Ошибка", "Введите модель и бортовой номер")
            return
        total = self.total_spin.value()
        bus = self.business_spin.value()
        eco = self.economy_spin.value()
        if bus + eco != total:
            QMessageBox.warning(self, "Ошибка", "Сумма мест должна равняться общему количеству")
            return
        logger.info("Клиент: запрос на добавление самолёта.")
        success = self.service.add_aircraft(self.model_edit.text(), self.tail_edit.text(), total, bus, eco)
        if success:
            QMessageBox.information(self, "Успех", f"Самолет {self.model_edit.text()} добавлен")
            self.aircraft_added.emit()
            self.accept()
        else:
            QMessageBox.critical(self, "Ошибка", "Не удалось добавить самолет")