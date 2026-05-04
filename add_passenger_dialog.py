# ui/dialogs/add_passenger_dialog.py
import logging
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, QLineEdit,
    QPushButton, QMessageBox, QDateEdit, QLabel
)
from PyQt6.QtCore import Qt, QDate, pyqtSignal
from services.passenger_service import PassengerService

logger = logging.getLogger(__name__)

class AddPassengerDialog(QDialog):
    passenger_added = pyqtSignal(int, str)  # ID, ФИО

    def __init__(self, parent=None, passenger_service: PassengerService = None):
        super().__init__(parent)
        self.service = passenger_service
        self.setWindowTitle("Добавление нового пассажира")
        self.setModal(True)
        self.setMinimumWidth(450)
        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout()
        form = QFormLayout()

        self.last_name = QLineEdit()
        self.last_name.setPlaceholderText("Иванов")
        form.addRow("Фамилия *:", self.last_name)

        self.first_name = QLineEdit()
        self.first_name.setPlaceholderText("Иван")
        form.addRow("Имя *:", self.first_name)

        self.middle_name = QLineEdit()
        self.middle_name.setPlaceholderText("Иванович")
        form.addRow("Отчество:", self.middle_name)

        pass_layout = QHBoxLayout()
        self.pass_series = QLineEdit()
        self.pass_series.setPlaceholderText("4510")
        self.pass_series.setMaxLength(4)
        pass_layout.addWidget(QLabel("Серия:"))
        pass_layout.addWidget(self.pass_series)
        self.pass_number = QLineEdit()
        self.pass_number.setPlaceholderText("123456")
        self.pass_number.setMaxLength(6)
        pass_layout.addWidget(QLabel("Номер:"))
        pass_layout.addWidget(self.pass_number)
        form.addRow("Паспорт *:", pass_layout)

        self.pass_issued = QLineEdit()
        self.pass_issued.setPlaceholderText("ОВД района ...")
        form.addRow("Кем выдан:", self.pass_issued)

        self.pass_date = QDateEdit()
        self.pass_date.setDate(QDate.currentDate().addYears(-2))
        self.pass_date.setCalendarPopup(True)
        form.addRow("Дата выдачи:", self.pass_date)

        self.birth_date = QDateEdit()
        self.birth_date.setDate(QDate.currentDate().addYears(-25))
        self.birth_date.setCalendarPopup(True)
        form.addRow("Дата рождения *:", self.birth_date)

        self.email = QLineEdit()
        self.email.setPlaceholderText("example@mail.ru")
        form.addRow("Email:", self.email)

        self.phone = QLineEdit()
        self.phone.setPlaceholderText("+79161234567")
        form.addRow("Телефон *:", self.phone)

        layout.addLayout(form)

        btn_layout = QHBoxLayout()
        save_btn = QPushButton("Сохранить")
        save_btn.clicked.connect(self.save)
        save_btn.setStyleSheet("background-color: #4CAF50; color: white; padding: 8px 16px; border: none; border-radius: 4px; font-weight: bold;")
        cancel_btn = QPushButton("Отмена")
        cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(save_btn)
        btn_layout.addWidget(cancel_btn)
        layout.addLayout(btn_layout)
        self.setLayout(layout)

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
        if not self.service.check_passport_unique(self.pass_series.text(), self.pass_number.text()):
            QMessageBox.warning(self, "Ошибка", "Пассажир с таким паспортом уже существует")
            return

        try:
            new_id, full_name = self.service.add_passenger(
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
            self.passenger_added.emit(new_id, full_name)
            QMessageBox.information(self, "Успех", f"Пассажир {full_name} добавлен")
            self.accept()
        except Exception as e:
            logger.error(f"Ошибка сохранения пассажира: {e}")
            QMessageBox.critical(self, "Ошибка", f"Не удалось добавить пассажира:\n{str(e)}")