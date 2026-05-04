# ui/dialogs/flight_manifest_dialog.py
import logging
from datetime import datetime
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QComboBox, QPushButton,
    QTableWidget, QTableWidgetItem, QLabel, QHeaderView, QMessageBox
)
from PyQt6.QtCore import QDate
from PyQt6.QtPrintSupport import QPrinter, QPrintPreviewDialog
from PyQt6.QtGui import QTextDocument
from services.flight_service import FlightService

logger = logging.getLogger(__name__)

class FlightManifestDialog(QDialog):
    def __init__(self, parent=None, flight_service: FlightService = None):
        super().__init__(parent)
        self.flight_service = flight_service
        self.setWindowTitle("Полетный лист")
        self.setModal(True)
        self.setMinimumWidth(800)
        self.setMinimumHeight(600)
        self.setup_ui()
        self.load_flights()

    def setup_ui(self):
        layout = QVBoxLayout()
        fl = QHBoxLayout()
        fl.addWidget(QLabel("Выберите рейс:"))
        self.flight_combo = QComboBox()
        self.flight_combo.currentIndexChanged.connect(self.load_manifest)
        fl.addWidget(self.flight_combo, 1)
        refresh_btn = QPushButton("Обновить")
        refresh_btn.clicked.connect(self.load_manifest)
        fl.addWidget(refresh_btn)
        layout.addLayout(fl)

        self.table = QTableWidget()
        self.table.setColumnCount(8)
        self.table.setHorizontalHeaderLabels(["№", "PNR", "Фамилия", "Имя", "Отчество", "Место", "Класс", "Статус"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        layout.addWidget(self.table)

        self.stats_label = QLabel()
        self.stats_label.setStyleSheet("background-color: #e3f2fd; padding: 10px;")
        layout.addWidget(self.stats_label)

        bl = QHBoxLayout()
        print_btn = QPushButton("Печать")
        print_btn.clicked.connect(self.print_manifest)
        bl.addWidget(print_btn)
        close_btn = QPushButton("Закрыть")
        close_btn.clicked.connect(self.accept)
        bl.addWidget(close_btn)
        layout.addLayout(bl)
        self.setLayout(layout)

    def load_flights(self):
        flights = self.flight_service.get_flights_for_selection()
        self.flight_data = {}
        self.flight_combo.clear()
        for f in flights:
            fid, num, route, dep = f
            text = f"{num} - {route} ({dep.strftime('%d.%m.%Y %H:%M')})"
            self.flight_data[text] = fid
            self.flight_combo.addItem(text)

    def load_manifest(self):
        text = self.flight_combo.currentText()
        if not text:
            return
        fid = self.flight_data.get(text)
        data = self.flight_service.get_flight_manifest(fid)
        self.display(data)
        self.update_stats(data)

    def display(self, data):
        self.table.setRowCount(len(data))
        for row, rec in enumerate(data):
            for col, val in enumerate(rec):
                if isinstance(val, datetime):
                    disp = val.strftime('%d.%m.%Y %H:%M')
                else:
                    disp = str(val) if val is not None else ""
                self.table.setItem(row, col, QTableWidgetItem(disp))

    def update_stats(self, data):
        total = sum(1 for r in data if r[8] == 'Active')
        eco = sum(1 for r in data if r[8] == 'Active' and r[9] == 'Economy')
        bus = sum(1 for r in data if r[8] == 'Active' and r[9] == 'Business')
        self.stats_label.setText(f"<b>Статистика:</b> Всего: {total} | Эконом: {eco} | Бизнес: {bus}")

    def print_manifest(self):
        # HTML-генерирование как в исходном проекте
        html = "<h1>Манифест</h1>"
        document = QTextDocument()
        document.setHtml(html)
        printer = QPrinter(QPrinter.PrinterMode.HighResolution)
        preview = QPrintPreviewDialog(printer, self)
        preview.paintRequested.connect(document.print)
        preview.exec()