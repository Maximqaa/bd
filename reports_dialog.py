# reports/reports_dialog.py
import logging
from datetime import datetime, timedelta
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QPushButton, QTableWidget,
    QTableWidgetItem, QLabel, QDateEdit, QComboBox, QHeaderView,
    QMessageBox, QGroupBox, QGridLayout, QFileDialog
)
from PyQt6.QtCore import Qt, QDate, QUrl, QMarginsF
from PyQt6.QtGui import QTextDocument, QPdfWriter, QPageSize, QPageLayout, QDesktopServices
from services.report_service import ReportService

try:
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.enum.table import WD_TABLE_ALIGNMENT
    DOCX_AVAILABLE = True
except ImportError:
    DOCX_AVAILABLE = False

try:
    from num2words import num2words
    NUM2WORDS_AVAILABLE = True
except ImportError:
    NUM2WORDS_AVAILABLE = False

logger = logging.getLogger(__name__)

class ReportsDialog(QDialog):
    """Диалог формирования отчетов"""

    def __init__(self, parent=None, report_service: ReportService = None):
        super().__init__(parent)
        self.report_service = report_service
        self.setWindowTitle("Отчеты о работе предприятия")
        self.setModal(True)
        self.setMinimumWidth(900)
        self.setMinimumHeight(700)
        self.setup_ui()
        self.report_data = []
        self.load_filters()

    def setup_ui(self):
        layout = QVBoxLayout()

        # Панель фильтров
        filter_group = QGroupBox("Параметры отчета")
        fgrid = QGridLayout()
        fgrid.addWidget(QLabel("Начальная дата:"), 0, 0)
        self.start_date = QDateEdit()
        self.start_date.setDate(QDate.currentDate().addMonths(-1))
        self.start_date.setCalendarPopup(True)
        fgrid.addWidget(self.start_date, 0, 1)
        fgrid.addWidget(QLabel("Конечная дата:"), 0, 2)
        self.end_date = QDateEdit()
        self.end_date.setDate(QDate.currentDate())
        self.end_date.setCalendarPopup(True)
        fgrid.addWidget(self.end_date, 0, 3)

        fgrid.addWidget(QLabel("Рейс:"), 1, 0)
        self.flight_combo = QComboBox()
        self.flight_combo.addItem("Все рейсы", None)
        fgrid.addWidget(self.flight_combo, 1, 1, 1, 3)

        # Кнопки
        btn_layout = QHBoxLayout()
        self.gen_btn = QPushButton("Сформировать отчет")
        self.gen_btn.clicked.connect(self.generate_report)
        self.gen_btn.setStyleSheet(
            "background-color: #4CAF50; color: white; padding: 8px 16px; border: none; border-radius: 4px;"
        )
        btn_layout.addWidget(self.gen_btn)

        self.export_btn = QPushButton("Экспорт в Word")
        self.export_btn.clicked.connect(self.export_to_word)
        self.export_btn.setEnabled(False)
        btn_layout.addWidget(self.export_btn)

        self.print_btn = QPushButton("Печать")
        self.print_btn.clicked.connect(self.print_report)
        self.print_btn.setEnabled(False)
        btn_layout.addWidget(self.print_btn)

        btn_layout.addStretch()
        fgrid.addLayout(btn_layout, 2, 0, 1, 4)
        filter_group.setLayout(fgrid)
        layout.addWidget(filter_group)

        # Итоговая информация
        self.summary_label = QLabel()
        self.summary_label.setStyleSheet(
            "background-color: #e8f5e9; padding: 15px; border-radius: 5px; font-size: 12pt;"
        )
        layout.addWidget(self.summary_label)

        # Таблица
        self.report_table = QTableWidget()
        self.report_table.setColumnCount(8)
        self.report_table.setHorizontalHeaderLabels([
            "Дата", "Рейс", "Маршрут", "Продано", "Выручка", "Загрузка %", "Ср. цена", "Статус"
        ])
        self.report_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.report_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        layout.addWidget(self.report_table)

        close_btn = QPushButton("Закрыть")
        close_btn.clicked.connect(self.accept)
        layout.addWidget(close_btn)
        self.setLayout(layout)

    def load_filters(self):
        """Загрузка рейсов в комбобокс."""
        query = "SELECT FlightID, FlightNumber FROM Flights ORDER BY FlightNumber"
        flights = self.report_service.db.execute_query(query)
        for f in flights:
            self.flight_combo.addItem(f[1], f[0])

    def generate_report(self):
        """Формирование отчета."""
        start = self.start_date.date().toPyDate()
        end = self.end_date.date().toPyDate()
        flight_id = self.flight_combo.currentData()
        self.report_data = self.report_service.get_sales_report(start, end, flight_id)
        self.display_report()
        self.update_summary(start, end, flight_id)
        self.export_btn.setEnabled(True)
        self.print_btn.setEnabled(True)
        logger.info(f"Отчет сформирован за {start} - {end}")

    def display_report(self):
        """Отображение отчета в таблице."""
        self.report_table.setRowCount(len(self.report_data))
        for row, rec in enumerate(self.report_data):
            date, flight_num, route, tickets, revenue, occupancy, avg_price, status = rec
            self.report_table.setItem(row, 0, QTableWidgetItem(date.strftime('%d.%m.%Y')))
            self.report_table.setItem(row, 1, QTableWidgetItem(str(flight_num)))
            self.report_table.setItem(row, 2, QTableWidgetItem(str(route)))
            self.report_table.setItem(row, 3, QTableWidgetItem(str(tickets)))
            self.report_table.setItem(row, 4, QTableWidgetItem(f"{revenue:,.2f}"))
            occ_item = QTableWidgetItem(f"{occupancy:.1f}%")
            if occupancy >= 80:
                occ_item.setBackground(Qt.GlobalColor.green)
            elif occupancy >= 50:
                occ_item.setBackground(Qt.GlobalColor.yellow)
            else:
                occ_item.setBackground(Qt.GlobalColor.red)
            self.report_table.setItem(row, 5, occ_item)
            self.report_table.setItem(row, 6, QTableWidgetItem(f"{avg_price:,.2f}"))
            self.report_table.setItem(row, 7, QTableWidgetItem(str(status)))
        self.total_tickets = sum(r[3] for r in self.report_data)
        self.total_revenue = sum(r[4] for r in self.report_data)

    def update_summary(self, start, end, flight_id):
        """Обновление итоговой информации."""
        if not self.report_data:
            self.summary_label.setText("Нет данных за выбранный период")
            return
        avg_occupancy = sum(r[5] for r in self.report_data) / len(self.report_data)
        total_flights, cancelled = self.report_service.get_flight_stats(start, end, flight_id)
        avg_price = self.total_revenue / self.total_tickets if self.total_tickets else 0
        summary = (
            f"<b>ИТОГИ ЗА ПЕРИОД {start} - {end}</b><br>"
            f"• Всего рейсов: {total_flights} (отменено: {cancelled})<br>"
            f"• Продано билетов: {self.total_tickets}<br>"
            f"• Общая выручка: {self.total_revenue:,.2f} ₽<br>"
            f"• Средняя загрузка: {avg_occupancy:.1f}%<br>"
            f"• Средняя цена билета: {avg_price:,.2f} ₽"
        )
        self.summary_label.setText(summary)

    def export_to_word(self):
        """Экспорт отчета в Word с вопросом об открытии."""
        if not DOCX_AVAILABLE:
            QMessageBox.warning(
                self,
                "Библиотека не установлена",
                "Для экспорта в Word установите:\npip install python-docx num2words"
            )
            return
        if not self.report_data:
            return

        try:
            doc = Document()
            title = doc.add_heading('Авиакомпания SkyWay', 0)
            title.alignment = WD_ALIGN_PARAGRAPH.CENTER
            subtitle = doc.add_heading('Отчет о продажах авиабилетов', 1)
            subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER

            period_para = doc.add_paragraph()
            period_para.add_run('Период: ').bold = True
            period_para.add_run(
                f"{self.start_date.date().toString('dd.MM.yyyy')} - {self.end_date.date().toString('dd.MM.yyyy')}"
            )
            if self.flight_combo.currentData():
                period_para.add_run(f"\nРейс: {self.flight_combo.currentText()}")
            doc.add_paragraph()

            table = doc.add_table(rows=1, cols=7)
            table.style = 'Light Grid Accent 1'
            table.alignment = WD_TABLE_ALIGNMENT.CENTER
            headers = ['Дата', 'Рейс', 'Маршрут', 'Билетов', 'Выручка (₽)', 'Загрузка', 'Ср. цена']
            for i, header in enumerate(headers):
                table.rows[0].cells[i].text = header
                table.rows[0].cells[i].paragraphs[0].runs[0].bold = True

            for rec in self.report_data:
                row_cells = table.add_row().cells
                row_cells[0].text = rec[0].strftime('%d.%m.%Y')
                row_cells[1].text = str(rec[1])
                row_cells[2].text = str(rec[2])
                row_cells[3].text = str(rec[3])
                row_cells[4].text = f"{rec[4]:,.2f}"
                row_cells[5].text = f"{rec[5]:.1f}%"
                row_cells[6].text = f"{rec[6]:,.2f}"

            doc.add_paragraph()
            summary_para = doc.add_paragraph()
            summary_para.add_run('ИТОГО:').bold = True
            summary_para.add_run(f'\nПродано билетов: {self.total_tickets}')
            summary_para.add_run(f'\nОбщая выручка: {self.total_revenue:,.2f} ₽')

            if NUM2WORDS_AVAILABLE:
                try:
                    rubles = int(self.total_revenue)
                    kopecks = int((self.total_revenue - rubles) * 100)
                    rubles_words = num2words(rubles, lang='ru')
                    summary_para.add_run(f'\n\nСумма прописью: {rubles_words} рублей {kopecks:02d} копеек')
                except Exception as e:
                    logger.warning(f"Ошибка преобразования суммы прописью: {e}")

            filename, _ = QFileDialog.getSaveFileName(
                self,
                "Сохранить отчет",
                f"Отчет_SkyWay_{datetime.now().strftime('%Y%m%d')}.docx",
                "Word Documents (*.docx)"
            )
            if filename:
                doc.save(filename)
                # Спрашиваем, открыть ли файл
                reply = QMessageBox.question(
                    self,
                    "Сохранение",
                    "Отчёт успешно сохранён.\n\nЖелаете открыть файл в программе просмотра?",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                    QMessageBox.StandardButton.Yes
                )
                if reply == QMessageBox.StandardButton.Yes:
                    QDesktopServices.openUrl(QUrl.fromLocalFile(filename))
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось экспортировать отчет:\n{str(e)}")

    def print_report(self):
        """Сохраняет отчёт в PDF и сразу открывает его."""
        if not self.report_data:
            QMessageBox.information(self, "Печать", "Нет данных для печати")
            return

        filename, _ = QFileDialog.getSaveFileName(
            self,
            "Сохранить отчёт как PDF",
            f"Отчёт_SkyWay_{datetime.now().strftime('%Y%m%d')}.pdf",
            "PDF Files (*.pdf)"
        )
        if not filename:
            return

        html = self.generate_report_html()
        document = QTextDocument()
        document.setHtml(html)

        writer = QPdfWriter(filename)
        writer.setPageSize(QPageSize(QPageSize.PageSizeId.A4))
        writer.setPageOrientation(QPageLayout.Orientation.Landscape)
        writer.setPageMargins(QMarginsF(10, 10, 10, 10))  # мм

        document.print(writer)
        QDesktopServices.openUrl(QUrl.fromLocalFile(filename))

    def generate_report_html(self) -> str:
        """Генерация HTML для отчёта."""
        start_date = self.start_date.date().toString('dd.MM.yyyy')
        end_date = self.end_date.date().toString('dd.MM.yyyy')

        html = f"""
        <!DOCTYPE html>
        <html><head><meta charset="utf-8">
        <style>
            body {{ font-family: Arial, sans-serif; margin: 20px; color: #000; }}
            h1 {{ color: #2196F3; text-align: center; }}
            h2 {{ color: #666; text-align: center; font-size: 16pt; }}
            .period {{ text-align: center; margin: 20px 0; font-size: 14pt; color: #000; }}
            table {{ border-collapse: collapse; width: 100%; margin-top: 20px; }}
            th {{ background-color: #2196F3; color: white; padding: 10px; }}
            td {{ border: 1px solid #ddd; padding: 8px; text-align: center; color: #000; }}
            tr:nth-child(even) {{ background-color: #f2f2f2; }}
            .summary {{ margin-top: 30px; padding: 15px; background-color: #e8f5e9; }}
            .total {{ font-size: 14pt; font-weight: bold; }}
            .footer {{ margin-top: 30px; text-align: right; font-style: italic; }}
            .high-occupancy {{ background-color: #c8e6c9 !important; }}
            .medium-occupancy {{ background-color: #fff9c4 !important; }}
            .low-occupancy {{ background-color: #ffcdd2 !important; }}
        </style></head><body>
        <h1>Авиакомпания SkyWay</h1>
        <h2>Отчет о продажах авиабилетов</h2>
        <div class="period"><b>Период:</b> {start_date} - {end_date}"""
        if self.flight_combo.currentData():
            html += f'<br><b>Рейс:</b> {self.flight_combo.currentText()}'
        html += '</div><table><thead><tr>'
        for header in ['Дата', 'Рейс', 'Маршрут', 'Продано билетов', 'Выручка (₽)', 'Загрузка', 'Ср. цена (₽)', 'Статус']:
            html += f'<th>{header}</th>'
        html += '</tr></thead><tbody>'

        total_tickets = 0
        total_revenue = 0
        for rec in self.report_data:
            date, flight_num, route, tickets, revenue, occupancy, avg_price, status = rec
            occ_class = 'high-occupancy' if occupancy >= 80 else ('medium-occupancy' if occupancy >= 50 else 'low-occupancy')
            html += f"""<tr>
                <td>{date.strftime('%d.%m.%Y')}</td>
                <td>{flight_num}</td><td>{route}</td><td>{tickets}</td>
                <td>{revenue:,.2f}</td>
                <td class="{occ_class}">{occupancy:.1f}%</td>
                <td>{avg_price:,.2f}</td><td>{status}</td></tr>"""
            total_tickets += tickets
            total_revenue += revenue
        avg_price_total = total_revenue / total_tickets if total_tickets else 0
        html += f"""</tbody></table>
        <div class="summary"><p class="total"><b>ИТОГО ЗА ПЕРИОД:</b></p>
        <p>• Продано билетов: <b>{total_tickets}</b></p>
        <p>• Общая выручка: <b>{total_revenue:,.2f} ₽</b></p>
        <p>• Средняя стоимость билета: <b>{avg_price_total:,.2f} ₽</b></p></div>
        <div class="footer"><p>Отчет сформирован: {datetime.now().strftime('%d.%m.%Y %H:%M')}</p>
        <p>_________________________ (подпись)</p></div></body></html>"""
        return html