# ui/dialogs/edit_passenger_dialog.py
import logging
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, QLineEdit,
    QPushButton, QMessageBox, QDateEdit, QLabel
)
from PyQt6.QtCore import QDate, pyqtSignal
from services.passenger_service import PassengerService

logger = logging.getLogger(__name__)

class EditPassengerDialog(QDialog):
    passenger_updated = pyqtSignal()

    def __init__(self, passenger_id: int, service: PassengerService, parent=None):
        super().__init__(parent)
        self.passenger_id = passenger_id
        self.service = service
        self.setWindowTitle("Редактирование пассажира")
        self.setModal(True)
        self.setMinimumWidth(450)
        self.setup_ui()
        self.load_data()

    def setup_ui(self):
        layout = QVBoxLayout()
        form = QFormLayout()

        self.last_name = QLineEdit()
        form.addRow("Фамилия *:", self.last_name)
        self.first_name = QLineEdit()
        form.addRow("Имя *:", self.first_name)
        self.middle_name = QLineEdit()
        form.addRow("Отчество:", self.middle_name)

        pass_layout = QHBoxLayout()
        self.pass_series = QLineEdit()
        self.pass_series.setMaxLength(4)
        pass_layout.addWidget(QLabel("Серия:"))
        pass_layout.addWidget(self.pass_series)
        self.pass_number = QLineEdit()
        self.pass_number.setMaxLength(6)
        pass_layout.addWidget(QLabel("Номер:"))
        pass_layout.addWidget(self.pass_number)
        form.addRow("Паспорт *:", pass_layout)

        self.pass_issued = QLineEdit()
        form.addRow("Кем выдан:", self.pass_issued)
        self.pass_date = QDateEdit()
        self.pass_date.setCalendarPopup(True)
        form.addRow("Дата выдачи:", self.pass_date)
        self.birth_date = QDateEdit()
        self.birth_date.setCalendarPopup(True)
        form.addRow("Дата рождения *:", self.birth_date)
        self.email = QLineEdit()
        form.addRow("Email:", self.email)
        self.phone = QLineEdit()
        form.addRow("Телефон *:", self.phone)
        self.miles_label = QLabel()
        form.addRow("Бонусные мили:", self.miles_label)

        layout.addLayout(form)
        btn_layout = QHBoxLayout()
        save_btn = QPushButton("Сохранить")
        save_btn.clicked.connect(self.save)
        save_btn.setStyleSheet("background-color: #2196F3; color: white; padding: 8px 16px; border: none; border-radius: 4px;")
        cancel_btn = QPushButton("Отмена")
        cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(save_btn)
        btn_layout.addWidget(cancel_btn)
        layout.addLayout(btn_layout)
        self.setLayout(layout)

    def load_data(self):
        data = self.service.get_passenger_by_id(self.passenger_id)
        if data:
            self.last_name.setText(data[0] or "")
            self.first_name.setText(data[1] or "")
            self.middle_name.setText(data[2] or "")
            self.pass_series.setText(data[3] or "")
            self.pass_number.setText(data[4] or "")
            self.pass_issued.setText(data[5] or "")
            if data[6]:
                self.pass_date.setDate(QDate.fromString(str(data[6]), "yyyy-MM-dd"))
            if data[7]:
                self.birth_date.setDate(QDate.fromString(str(data[7]), "yyyy-MM-dd"))
            self.email.setText(data[8] or "")
            self.phone.setText(data[9] or "")
            self.miles_label.setText(f"{data[10]:,}" if data[10] else "0")

    def save(self):
        if not self.last_name.text() or not self.first_name.text():
            QMessageBox.warning(self, "Ошибка", "Фамилия и имя обязательны")
            return
        if not self.pass_series.text() or not self.pass_number.text():
            QMessageBox.warning(self, "Ошибка", "Паспортные данные обязательны")
            return
        if not self.phone.text():
            QMessageBox.warning(self, "Ошибка", "Телефон обязателен")
            return
        if not self.service.check_passport_unique(self.pass_series.text(), self.pass_number.text(), self.passenger_id):
            QMessageBox.warning(self, "Ошибка", "Пассажир с таким паспортом уже существует")
            return
        logger.info("Клиент: запрос на обновление пассажира.")

        success = self.service.update_passenger(
            self.passenger_id,
            self.last_name.text(),
            self.first_name.text(),
            self.middle_name.text(),
            self.pass_series.text(),
            self.pass_number.text(),
            self.pass_issued.text(),
            self.pass_date.date().toPyDate() if self.pass_date.date().isValid() else None,
            self.birth_date.date().toPyDate(),
            self.email.text(),
            self.phone.text()
        )
        if success:
            QMessageBox.information(self, "Успех", "Данные пассажира обновлены")
            self.passenger_updated.emit()
            self.accept()
        else:
            QMessageBox.critical(self, "Ошибка", "Не удалось обновить данные")