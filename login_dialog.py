# ui/dialogs/login_dialog.py
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QFormLayout, QLineEdit,
    QPushButton, QLabel, QMessageBox
)
from PyQt6.QtCore import Qt
from services.auth_service import AuthService

class LoginDialog(QDialog):
    def __init__(self, auth_service: AuthService, parent=None):
        super().__init__(parent)
        self.auth_service = auth_service
        self.setWindowTitle("Вход в систему")
        self.setModal(True)
        self.setFixedSize(300, 200)
        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout()
        title = QLabel("<b>Авиакомпания SkyWay</b>")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)
        layout.addWidget(QLabel("Авторизация продавца"))

        form = QFormLayout()
        self.login_edit = QLineEdit()
        self.login_edit.setPlaceholderText("Логин")
        form.addRow("Логин:", self.login_edit)

        self.password_edit = QLineEdit()
        self.password_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.password_edit.setPlaceholderText("Пароль")
        form.addRow("Пароль:", self.password_edit)
        layout.addLayout(form)

        btn_layout = QVBoxLayout()
        login_btn = QPushButton("Войти")
        login_btn.clicked.connect(self.login)
        login_btn.setDefault(True)
        btn_layout.addWidget(login_btn)

        cancel_btn = QPushButton("Выход")
        cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(cancel_btn)
        layout.addLayout(btn_layout)

        self.error_label = QLabel("")
        self.error_label.setStyleSheet("color: red;")
        self.error_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.error_label)

        self.setLayout(layout)

    def login(self):
        login = self.login_edit.text().strip()
        password = self.password_edit.text()
        if not login or not password:
            self.error_label.setText("Введите логин и пароль")
            return

        success, error = self.auth_service.authenticate(login, password)
        if success:
            self.accept()
        else:
            self.error_label.setText(error)