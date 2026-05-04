# ui/dialogs/return_ticket_dialog.py
import logging
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QPushButton, QTableWidget,
    QTableWidgetItem, QLabel, QLineEdit, QHeaderView, QMessageBox
)
from PyQt6.QtCore import Qt
from services.ticket_service import TicketService

logger = logging.getLogger(__name__)

class ReturnTicketDialog(QDialog):
    def __init__(self, parent=None, ticket_service: TicketService = None):
        super().__init__(parent)
        self.ticket_service = ticket_service
        self.setWindowTitle("Возврат билета")
        self.setModal(True)
        self.setMinimumWidth(500)
        self.setup_ui()
        self.load_tickets()

    def setup_ui(self):
        layout = QVBoxLayout()
        sl = QHBoxLayout()
        sl.addWidget(QLabel("Поиск по PNR или ФИО:"))
        self.search_edit = QLineEdit()
        self.search_edit.textChanged.connect(self.filter)
        sl.addWidget(self.search_edit)
        layout.addLayout(sl)

        self.table = QTableWidget()
        self.table.setColumnCount(7)
        self.table.setHorizontalHeaderLabels(["PNR", "Пассажир", "Рейс", "Маршрут", "Вылет", "Место", "Цена"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.itemSelectionChanged.connect(self.on_select)
        layout.addWidget(self.table)

        self.info_label = QLabel()
        self.info_label.setStyleSheet("background-color: #fff3cd; padding: 10px; border-radius: 5px;")
        self.info_label.setWordWrap(True)
        layout.addWidget(self.info_label)

        bl = QHBoxLayout()
        self.ret_btn = QPushButton("Оформить возврат")
        self.ret_btn.clicked.connect(self.return_ticket)
        self.ret_btn.setEnabled(False)
        self.ret_btn.setStyleSheet("background-color: #f44336; color: white; padding: 10px 20px; border: none; border-radius: 4px; font-weight: bold;")
        cancel_btn = QPushButton("Закрыть")
        cancel_btn.clicked.connect(self.reject)
        bl.addWidget(self.ret_btn)
        bl.addWidget(cancel_btn)
        layout.addLayout(bl)
        self.setLayout(layout)
        self.all_tickets = []

    def load_tickets(self):
        self.all_tickets = self.ticket_service.get_active_tickets()
        self.display(self.all_tickets)

    def display(self, tickets):
        self.table.setRowCount(len(tickets))
        for row, t in enumerate(tickets):
            tid, pnr, passenger, flight_num, route, departure, seat, price, cls = t
            self.table.setItem(row, 0, QTableWidgetItem(pnr))
            self.table.setItem(row, 1, QTableWidgetItem(passenger))
            self.table.setItem(row, 2, QTableWidgetItem(flight_num))
            self.table.setItem(row, 3, QTableWidgetItem(route))
            self.table.setItem(row, 4, QTableWidgetItem(departure.strftime('%d.%m.%Y %H:%M')))
            self.table.setItem(row, 5, QTableWidgetItem(f"{seat} ({cls})"))
            price_item = QTableWidgetItem(f"{price:,.2f} ₽")
            self.table.setItem(row, 6, price_item)
            # сохраняем ticket_id в первом столбце
            self.table.item(row, 0).setData(Qt.ItemDataRole.UserRole, tid)

    def filter(self):
        text = self.search_edit.text().lower()
        if not text:
            self.display(self.all_tickets)
            return
        filtered = [t for t in self.all_tickets
                    if text in t[1].lower() or text in t[2].lower() or text in t[3].lower()]
        self.display(filtered)

    def on_select(self):
        if self.table.selectedItems():
            self.ret_btn.setEnabled(True)
            row = self.table.selectedItems()[0].row()
            price_text = self.table.item(row, 6).text()
            price = float(price_text.replace('₽', '').replace(',', '').strip())
            # Упрощённый расчёт штрафа
            hours_before = 48  # заглушка
            if hours_before > 24:
                penalty = price * 0.1
            elif hours_before > 2:
                penalty = price * 0.25
            else:
                penalty = price * 0.5
            refund = price - penalty
            self.info_label.setText(
                f"<b>Информация о возврате:</b><br>"
                f"Стоимость билета: {price:,.2f} ₽<br>"
                f"Штраф: {penalty:,.2f} ₽<br>"
                f"<b>К возврату: {refund:,.2f} ₽</b>"
            )
        else:
            self.ret_btn.setEnabled(False)
            self.info_label.setText("")

    def return_ticket(self):
        row = self.table.selectedItems()[0].row()
        ticket_id = self.table.item(row, 0).data(Qt.ItemDataRole.UserRole)
        reply = QMessageBox.question(self, "Подтверждение", "Оформить возврат?")
        if reply != QMessageBox.StandardButton.Yes:
            return
        logger.info("Клиент: запрос на возврат билета.")
        success, result = self.ticket_service.return_ticket(ticket_id)
        if success:
            QMessageBox.information(self, "Возврат оформлен",
                                    f"Сумма возврата: {result['return_amount']:,.2f} ₽\nШтраф: {result['penalty']:,.2f} ₽")
            self.load_tickets()
            self.search_edit.clear()
            self.info_label.setText("")
            self.ret_btn.setEnabled(False)
        else:
            QMessageBox.critical(self, "Ошибка", result.get('error', 'Неизвестная ошибка'))