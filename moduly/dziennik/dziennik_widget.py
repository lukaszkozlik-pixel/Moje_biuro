# moduly/dziennik/dziennik_widget.py

from PySide6.QtWidgets import (QWidget, QVBoxLayout, QTableWidget, QPushButton,
                               QLabel, QHBoxLayout, QFormLayout,
                               QHeaderView, QLineEdit,
                               QMessageBox, QComboBox, QTableWidgetItem, QFrame,
                               QProgressDialog, QApplication)

from PySide6.QtCore import Qt, QDate
from PySide6.QtGui import QTextDocument, QTextCursor

from .entry_dialog import EntryDialog
from .calendar import EventCalendarWidget
from style import MODULE_STYLE


class DziennikModule(QWidget):
    def __init__(self, db_manager):  # <--- ZMIANA: tylko db_manager, bez password i db_path
        super().__init__()
        self.setStyleSheet(MODULE_STYLE)
        self.db = db_manager  # <--- ZMIANA: przechowywanie wspólnego singletona

        self.main_layout = QHBoxLayout(self)

        self.init_ui()

        # Wczytanie danych na start
        self.load_daily_data()
        self.refresh_yearly_report()

    def init_ui(self):
        # Zwiększamy odstępy w głównym oknie
        self.main_layout.setContentsMargins(15, 15, 15, 15)
        self.main_layout.setSpacing(20)

        # ==========================================
        # LEWA KOLUMNA: Kalendarz + Statystyki Roczne
        # ==========================================
        left_layout = QVBoxLayout()
        left_layout.setSpacing(15)

        # 1. Kalendarz
        self.calendar = EventCalendarWidget()
        self.calendar.setFirstDayOfWeek(Qt.Monday)
        self.calendar.setMaximumHeight(250)
        self.calendar.setGridVisible(True)
        self.calendar.clicked.connect(self.load_daily_data)
        left_layout.addWidget(self.calendar)

        # 2. Legenda kropek
        legend_layout = QHBoxLayout()
        legend_layout.setContentsMargins(0, 0, 0, 0)
        legend_items = [
            ("#2ec4b6", "Przychód"),
            ("#e71d36", "Koszt"),
            ("#9b59b6", "ZUS"),
            ("#3498db", "Inne")
        ]
        for color_hex, label_text in legend_items:
            lbl = QLabel(f"<span style='color: {color_hex}; font-size: 16px;'>●</span> <span style='font-size: 12px;'>{label_text}</span>")
            legend_layout.addWidget(lbl)
        legend_layout.addStretch()
        left_layout.addLayout(legend_layout)

        # 3. Przyciski pod kalendarzem
        buttons_left_layout = QHBoxLayout()
        self.btn_today = QPushButton("📅 Wróć do dzisiaj")
        self.btn_today.setStyleSheet("padding: 6px; background-color: #ecf0f1; border: 1px solid #bdc3c7; border-radius: 4px; color: black;")
        self.btn_today.clicked.connect(self.go_to_today)

        self.btn_calc_colors = QPushButton("📊 Generuj raport miesięczny")
        self.btn_calc_colors.setStyleSheet("padding: 6px; font-weight: bold; background-color: #B9E6E6; color: black; border-radius: 4px;")
        self.btn_calc_colors.clicked.connect(self.calculate_monthly_diff)
        
        # PRZYCISK RAPORTU ROCZNEGO
        self.btn_calc_yearly = QPushButton("📊 Generuj raport roczny")
        self.btn_calc_yearly.setStyleSheet("padding: 6px; font-weight: bold; background-color: #A0DEFF; color: black; border-radius: 4px;")
        self.btn_calc_yearly.clicked.connect(self.calculate_yearly_diff)

        buttons_left_layout.addWidget(self.btn_today)
        buttons_left_layout.addWidget(self.btn_calc_colors)
        buttons_left_layout.addWidget(self.btn_calc_yearly)
        left_layout.addLayout(buttons_left_layout)

        # 4. Statystyki roczne
        stat_header_layout = QHBoxLayout()
        stat_header_layout.addWidget(QLabel("<b>Statystyki za rok:</b>"))
        self.year_combo = QComboBox()
        self.year_combo.setMinimumWidth(100)
        self.year_combo.setStyleSheet("padding: 4px;")
        curr_y = QDate.currentDate().year()
        for y in range(curr_y - 2, curr_y + 5):
            self.year_combo.addItem(str(y))
        self.year_combo.setCurrentText(str(curr_y))
        self.year_combo.currentTextChanged.connect(self.refresh_yearly_report)
        stat_header_layout.addWidget(self.year_combo)
        stat_header_layout.addStretch()
        left_layout.addLayout(stat_header_layout)

        # Tabela statystyk rocznych
        self.summary_table = QTableWidget()
        self.summary_table.setColumnCount(4)
        self.summary_table.setHorizontalHeaderLabels(["M-c", "Przychód", "Koszt", "Zysk"])
        self.summary_table.verticalHeader().setVisible(False)
        self.summary_table.setAlternatingRowColors(True)
        self.summary_table.setStyleSheet("alternate-background-color: #f9f9f9;")

        sum_header = self.summary_table.horizontalHeader()
        sum_header.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        sum_header.setSectionResizeMode(1, QHeaderView.Stretch)
        sum_header.setSectionResizeMode(2, QHeaderView.Stretch)
        sum_header.setSectionResizeMode(3, QHeaderView.Stretch)
        left_layout.addWidget(self.summary_table)

        # Podsumowanie roczne na ciemnym tle
        self.label_yearly_total = QLabel("Suma roczna: 0.00 zł")
        self.label_yearly_total.setAlignment(Qt.AlignCenter)
        self.label_yearly_total.setStyleSheet("font-size: 15px; font-weight: bold; background: #2c3e50; color: white; padding: 12px; border-radius: 4px;")
        left_layout.addWidget(self.label_yearly_total)

        self.main_layout.addLayout(left_layout, 1)

        # ==========================================
        # PRAWA KOLUMNA: Dziennik, wyszukiwanie
        # ==========================================
        right_column = QVBoxLayout()
        right_column.setSpacing(12)

        # Pasek narzędziowy: Data i Szukanie
        top_right_bar = QHBoxLayout()
        self.date_label = QLabel()
        self.date_label.setStyleSheet("font-size: 18px; font-weight: bold; color: #2c3e50;")
        top_right_bar.addWidget(self.date_label)
        top_right_bar.addStretch()

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("🔍 Szukaj po adresie / nazwie...")
        self.search_input.setMinimumWidth(250)
        self.search_input.setStyleSheet("padding: 5px; border: 1px solid #ccc; border-radius: 4px;")
        self.search_input.returnPressed.connect(self.search_entries)

        self.btn_search = QPushButton("Szukaj")
        self.btn_search.setStyleSheet("padding: 5px 15px; background-color: #34495e; color: white; border-radius: 4px;")
        self.btn_search.clicked.connect(self.search_entries)

        self.btn_clear_search = QPushButton("Wyczyść")
        self.btn_clear_search.setToolTip("Wyczyść wyszukiwanie")
        self.btn_clear_search.setStyleSheet("padding: 5px 10px; background-color: #34495e; border: 1px solid #bdc3c7; border-radius: 4px; color: white;")
        self.btn_clear_search.clicked.connect(self.clear_search)

        top_right_bar.addWidget(self.search_input)
        top_right_bar.addWidget(self.btn_search)
        top_right_bar.addWidget(self.btn_clear_search)
        right_column.addLayout(top_right_bar)

        # Główna tabela
        self.table = QTableWidget()
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setAlternatingRowColors(True)
        self.table.setStyleSheet("""
            QTableWidget { alternate-background-color: #f4f6f7; border: 1px solid #bdc3c7; }
            QHeaderView::section { background-color: #ecf0f1; font-weight: bold; }
        """)
        self.table.itemDoubleClicked.connect(self.open_edit_dialog)
        right_column.addWidget(self.table, 1)

        # Pasek akcji i podsumowań na dole
        bottom_right_layout = QHBoxLayout()

        # Przyciski akcji
        actions_layout = QVBoxLayout()
        self.btn_add = QPushButton("➕ Dodaj wpis")
        self.btn_add.setStyleSheet("padding: 10px; font-size: 14px; font-weight: bold; background-color: #27ae60; color: white; border-radius: 4px;")
        self.btn_add.clicked.connect(self.open_add_dialog)

        self.btn_delete = QPushButton("🗑 Usuń zaznaczone")
        self.btn_delete.setStyleSheet("padding: 8px; font-weight: bold; background-color: #e74c3c; color: white; border-radius: 4px;")
        self.btn_delete.clicked.connect(self.delete_selected_entry)

        actions_layout.addWidget(self.btn_add)
        actions_layout.addWidget(self.btn_delete)

        bottom_right_layout.addLayout(actions_layout)

        # Panel podsumowania (Karta widgetu)
        summary_frame = QFrame()
        summary_frame.setStyleSheet("""
            QFrame { background-color: #ffffff; border: 1px solid #dcdde1; border-radius: 8px; }
            QLabel { border: none; }
        """)
        summary_form = QFormLayout(summary_frame)
        summary_form.setContentsMargins(20, 15, 20, 15)
        summary_form.setSpacing(15)

        self.label_day_total = QLabel("0.00 zł")
        self.label_day_total.setStyleSheet("font-size: 20px; font-weight: bold; color: #2980b9;")
        self.label_month_total = QLabel("0.00 zł")
        self.label_month_total.setStyleSheet("font-size: 24px; font-weight: bold; color: #27ae60;")

        lbl_day = QLabel("Suma dnia:")
        lbl_day.setStyleSheet("font-size: 16px; color: #7f8fa6; font-weight: bold;")
        lbl_month = QLabel("Suma miesiąca:")
        lbl_month.setStyleSheet("font-size: 16px; color: #7f8fa6; font-weight: bold;")

        summary_form.addRow(lbl_day, self.label_day_total)
        summary_form.addRow(lbl_month, self.label_month_total)

        bottom_right_layout.addWidget(summary_frame)

        right_column.addLayout(bottom_right_layout)

        self.main_layout.addLayout(right_column, 2)

    def go_to_today(self):
        self.calendar.setSelectedDate(QDate.currentDate())
        self.load_daily_data()

    def open_edit_dialog(self):
        row = self.table.currentRow()
        if row != -1:
            # Pobieramy ukrytą datę z 1 kolumny i przekształcamy w QDate
            date_str = self.table.item(row, 0).text()
            entry_date = QDate.fromString(date_str, "yyyy-MM-dd")
            
            adres = self.table.item(row, 1).text()

            try:
                przychod_str = self.table.item(row, 2).text().replace(" zł", "").replace(",", ".")
                koszt_str = self.table.item(row, 3).text().replace(" zł", "").replace(",", ".")
                przychod = float(przychod_str)
                koszt = float(koszt_str)
            except ValueError:
                przychod = 0.0
                koszt = 0.0

            opis_widget = self.table.cellWidget(row, 4)
            if isinstance(opis_widget, QLabel):
                opis = opis_widget.text()
            else:
                opis = self.table.item(row, 4).text() if self.table.item(row, 4) else ""

            # Inicjujemy okno dialogowe z pobraną datą
            dialog = EntryDialog(self, current_date=entry_date)
            dialog.setWindowTitle("Edytuj wpis")

            dialog.adres_input.setText(adres)
            dialog.przychod_input.setValue(przychod)
            dialog.koszt_input.setValue(koszt)
            dialog.opis_input.setHtml(opis)

            if dialog.exec():
                new_data = dialog.get_data()
                eid = self.table.item(row, 0).data(Qt.UserRole)

                # ZMIANA: Zaktualizowana baza danych musi przyjąć parametr new_data['data']
                self.db.update_entry(eid, new_data['data'], new_data['adres'], 
                                     new_data['przychod'], new_data['koszt'], new_data['opis'])

                # Przestawiamy kalendarz na datę wybraną w oknie dialogowym
                new_qdate = QDate.fromString(new_data['data'], "yyyy-MM-dd")
                self.calendar.setSelectedDate(new_qdate)

                if self.search_input.text().strip():
                    self.search_entries()
                else:
                    self.load_daily_data()

    def load_daily_data(self):
        date_str = self.calendar.selectedDate().toString("yyyy-MM-dd")
        self.date_label.setText(f"Wpisy z dnia: {date_str}")
        rows = self.db.get_entries_for_date(date_str)  # NOWY DB
        self.table.setRowCount(0)
        self.table.blockSignals(True)

        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels(["Data", "Adres", "Przychód", "Koszt", "Opis"])
        self.table.setColumnHidden(0, True)

        header = self.table.horizontalHeader()
        header.setSectionResizeMode(1, QHeaderView.Interactive)
        header.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(4, QHeaderView.Stretch)

        for i, row in enumerate(rows):
            self.table.insertRow(i)

            item_date = QTableWidgetItem(date_str)
            item_date.setData(Qt.UserRole, row[4])
            self.table.setItem(i, 0, item_date)

            self.table.setItem(i, 1, QTableWidgetItem(str(row[0])))

            item_inc = QTableWidgetItem(f"{row[1]:.2f} zł")
            item_inc.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            self.table.setItem(i, 2, item_inc)

            item_cost = QTableWidgetItem(f"{row[2]:.2f} zł")
            item_cost.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            self.table.setItem(i, 3, item_cost)

            val = row[3]
            label = QLabel()
            label.setText(str(val))
            label.setWordWrap(True)
            label.setContentsMargins(5, 5, 5, 5)
            label.setAttribute(Qt.WA_TransparentForMouseEvents)
            self.table.setCellWidget(i, 4, label)
            self.table.setItem(i, 4, QTableWidgetItem(""))

        self.table.resizeRowsToContents()
        self.table.blockSignals(False)

        day_netto = sum(row[1] - row[2] for row in rows)
        self.label_day_total.setText(f"{day_netto:,.2f} zł".replace(',', ' '))

        m_inc, m_cst = self.db.get_monthly_totals(date_str[:7])  # NOWY DB
        val_inc = m_inc if m_inc is not None else 0.0
        val_cst = m_cst if m_cst is not None else 0.0
        self.label_month_total.setText(f"{(val_inc - val_cst):,.2f} zł".replace(',', ' '))

        self.refresh_calendar_dots()
        self.refresh_yearly_report()

    def refresh_yearly_report(self):
        year = self.year_combo.currentText()
        data = self.db.get_yearly_report(year)  # NOWY DB
        self.summary_table.setRowCount(0)
        total = 0

        for i, (m, inc, cst, net) in enumerate(data):
            self.summary_table.insertRow(i)

            item_m = QTableWidgetItem(m)
            self.summary_table.setItem(i, 0, item_m)

            item_inc = QTableWidgetItem(f"{inc:.2f}")
            item_inc.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            self.summary_table.setItem(i, 1, item_inc)

            item_cst = QTableWidgetItem(f"{cst:.2f}")
            item_cst.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            self.summary_table.setItem(i, 2, item_cst)

            item_net = QTableWidgetItem(f"{net:.2f} zł")
            item_net.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            if net < 0:
                item_net.setForeground(Qt.red)
            self.summary_table.setItem(i, 3, item_net)

            total += net

        self.label_yearly_total.setText(f"Suma roczna ({year}): {total:.2f} zł")

    def open_add_dialog(self):
        # Pobieramy datę zaznaczoną w kalendarzu
        current_date = self.calendar.selectedDate()
        d = EntryDialog(self, current_date=current_date)
        d.setWindowModality(Qt.WindowModal)
        
        if d.exec():
            data = d.get_data()
            
            # Dodajemy wpis używając daty z formularza (data['data'])
            self.db.add_entry(data['data'],
                              data['adres'], data['przychod'], data['koszt'], data['opis'])
            
            # Przeskakujemy na datę z formularza i odświeżamy
            new_date = QDate.fromString(data['data'], "yyyy-MM-dd")
            self.calendar.setSelectedDate(new_date)
            self.load_daily_data()

    def delete_selected_entry(self):
        row = self.table.currentRow()
        if row != -1:
            eid = self.table.item(row, 0).data(Qt.UserRole)
            if QMessageBox.question(self, "Usuń", "Na pewno?") == QMessageBox.Yes:
                # NOWY DB
                self.db.delete_entry(eid)
                if self.search_input.text().strip():
                    self.search_entries()
                else:
                    self.load_daily_data()

    def get_colored_sum(self, html_text, target_hex_color):
        import re

        doc = QTextDocument()
        doc.setHtml(html_text)

        total = 0.0
        cursor = QTextCursor(doc)
        target_color = target_hex_color.lower()

        while not cursor.atEnd():
            fmt = cursor.charFormat()
            bg_color = fmt.background().color().name().lower()

            if bg_color == target_color:
                while not cursor.atEnd():
                    cursor.movePosition(QTextCursor.NextCharacter, QTextCursor.KeepAnchor)
                    if cursor.charFormat().background().color().name().lower() != target_color:
                        cursor.movePosition(QTextCursor.PreviousCharacter, QTextCursor.KeepAnchor)
                        break

                end_pos = cursor.position()
                block_text = cursor.selectedText()

                found_numbers = re.findall(r'\d+[.,]\d+|\d+', block_text)

                for num_str in found_numbers:
                    clean_num = num_str.replace(',', '.')
                    try:
                        val = float(clean_num)
                        total += val
                    except ValueError:
                        continue

                cursor.setPosition(end_pos)
                cursor.clearSelection()

                if not cursor.atEnd():
                    cursor.movePosition(QTextCursor.NextCharacter)
            else:
                cursor.movePosition(QTextCursor.NextCharacter)

        return total

    def calculate_monthly_diff(self):
        date_str = self.calendar.selectedDate().toString("yyyy-MM-dd")
        month_str = date_str[:7]

        descriptions = self.db.get_all_descriptions_for_month(month_str)  # NOWY DB

        total_yellow = 0.0
        total_orange = 0.0
        total_red = 0.0
        

        COLOR_YELLOW = "#ffff00"
        COLOR_ORANGE = "#ffaa00"
        COLOR_RED = "#e74c3c"
        COLOR_BLUE = "#55ffff"

        for html in descriptions:
            if html:
                total_yellow += self.get_colored_sum(html, COLOR_YELLOW)
                total_orange += self.get_colored_sum(html, COLOR_ORANGE)
                total_red += self.get_colored_sum(html, COLOR_RED)

        stats = {}
        from PySide6.QtGui import QTextDocument, QTextCursor

        for html in descriptions:
            if not html:
                continue
            doc = QTextDocument()
            doc.setHtml(html)
            cursor = QTextCursor(doc)

            target_color = COLOR_BLUE

            while not cursor.atEnd():
                fmt = cursor.charFormat()

                if fmt.background().color().name().lower() == target_color:

                    while not cursor.atEnd():
                        char_fmt = cursor.charFormat()
                        curr_char = doc.characterAt(cursor.position())

                        if char_fmt.background().color().name().lower() == target_color:
                            cursor.movePosition(QTextCursor.NextCharacter, QTextCursor.KeepAnchor)
                        elif curr_char.isspace():
                            cursor.movePosition(QTextCursor.NextCharacter, QTextCursor.KeepAnchor)
                        else:
                            break

                    raw_text = cursor.selectedText()
                    clean_phrase = " ".join(raw_text.replace('\u2029', ' ').split()).upper()

                    if clean_phrase:
                        stats[clean_phrase] = stats.get(clean_phrase, 0) + 1

                    cursor.clearSelection()
                else:
                    cursor.movePosition(QTextCursor.NextCharacter)

        diff = total_yellow - total_orange
        tax_level = self.db.get_setting('tax_level', '12')  # NOWY DB - z bazy zamiast config
        try:
            tax_rate = float(tax_level) / 100
        except (ValueError, TypeError):
            tax_rate = 0.12
        tax = diff * tax_rate if diff > 0 else 0.0

        REP_YELLOW = "#ffff01"
        REP_ORANGE = "#ffaa01"
        REP_RED = "#e74c3d"
        REP_CYAN = "#55fffe"
        TITLE_GREY = "#E5E5E5"
        COLOR_TAX = "#FF0000"
        COLOR_PROFIT = "#008000"

        # PBIEGANIE WARTOŚCI MARŻY Z USTAWIEŃ (Domyślnie 20.00 zł jeśli nie ustawiono)
        margin_setting = self.db.get_setting('store_margin', '20')
        try:
            store_margin = float(margin_setting)
        except (ValueError, TypeError):
            store_margin = 20.0

        if not stats:
            polecenia_sklepow = "Brak poleceń ze sklepów."
        else:
            sorted_stats = sorted(stats.items(), key=lambda x: x[1], reverse=True)
            report = ["Podsumowanie prowizji sklepów:\n"]

            for phrase, count in sorted_stats:
                report.append(f"<span style='background-color: {REP_CYAN}; color: black;'>{phrase}: {count} szt.</span>\n")

            total_blue = sum(stats.values())
            total_margin_val = total_blue * store_margin  # <--- UŻYCIE ZMIENNEJ MARŻY
            report.append("-" * 40)
            report.append(
                f"\nŁĄCZNIE: <span style='background-color: {REP_CYAN}; color: black;'>{total_blue} szt.</span> | "
                f"KWOTA: <span style='background-color: {REP_CYAN}; color: black;'>{total_margin_val:.2f} zł</span>"
            )

            polecenia_sklepow = "".join(report)

        diff = total_yellow - total_orange
        tax = diff * tax_rate if diff > 0 else 0.0

        summary_html = f"""<pre style="font-family: 'Courier New'; font-size: 14px;">
<span style="background-color: {TITLE_GREY}; color: black;">{'/'*40}</span>
<b>Raport miesięczny:    {month_str}</b>
{'='*40}
Przychody:            <span style="background-color: {REP_YELLOW}; color: black;">{total_yellow:>10.2f} zł</span>
W tym bezgotówkowo:   <span style="background-color: {REP_RED}; color: white;">{total_red:>10.2f} zł</span>

Koszty:               <span style="background-color: {REP_ORANGE}; color: black;">{total_orange:>10.2f} zł</span>
{'-'*40}
ZYSK:                 <span style="background-color: {COLOR_PROFIT}; color: white;">{diff:>10.2f} zł</span>
PODATEK ({int(tax_rate*100)}%):        <span style="background-color: {COLOR_TAX}; color: white;">{tax:>10.2f} zł</span>

{'='*40}
{polecenia_sklepow}
</pre>"""

        dialog = EntryDialog(self)
        dialog.setWindowTitle(f"RAPORT MIESIĘCZNY - {month_str}")

        dialog.koszt_input.setValue(round(tax, 2))
        dialog.adres_input.setText(f"RAPORT MIESIĘCZNY: {month_str}")
        dialog.opis_input.setHtml(summary_html)

        if dialog.exec():
            data = dialog.get_data()

            year = int(month_str[:4])
            month = int(month_str[5:7])
            last_day = QDate(year, month, 1).daysInMonth()
            last_date_str = f"{year}-{month:02d}-{last_day:02d}"

            report_title = data['adres']
            existing_entries = self.db.get_entries_for_date(last_date_str)

            target_id = None
            for entry in existing_entries:
                if entry[0] == report_title:
                    target_id = entry[4]
                    break

            if target_id:
                confirm = QMessageBox.question(
                    self, "Zduplikowany wpis",
                    f"Raport '{report_title}' dla tego dnia już istnieje. Czy chcesz go zaktualizować?",
                    QMessageBox.Yes | QMessageBox.No
                )
                if confirm == QMessageBox.Yes:
                    self.db.update_entry(target_id, data['adres'], data['przychod'], data['koszt'], data['opis'])
            else:
                self.db.add_entry(last_date_str, data['adres'], data['przychod'], data['koszt'], data['opis'])

            self.calendar.setSelectedDate(QDate(year, month, last_day))
            self.load_daily_data()


    def calculate_yearly_diff(self):
        # Pobieramy rok aktualnie wybrany w rozwijanej liście statystyk rocznych
        year_str = self.year_combo.currentText()
        try:
            year = int(year_str)
        except ValueError:
            year = QDate.currentDate().year()
            year_str = str(year)

        # Tworzymy okno postępu (12 miesięcy do przetworzenia)
        progress = QProgressDialog("Generowanie raportu rocznego...", "Anuluj", 0, 12, self)
        progress.setWindowTitle("Proszę czekać")
        progress.setWindowModality(Qt.WindowModal)
        progress.setMinimumDuration(0)
        progress.setValue(0)

        total_yellow = 0.0
        total_orange = 0.0
        total_red = 0.0
        stats = {}

        COLOR_YELLOW = "#ffff00"
        COLOR_ORANGE = "#ffaa00"
        COLOR_RED = "#e74c3c"
        COLOR_BLUE = "#55ffff"

        # Iterujemy przez wszystkie 12 miesięcy danego roku
        for month in range(1, 13):
            # Sprawdzamy, czy użytkownik nie kliknął "Anuluj"
            if progress.wasCanceled():
                return

            progress.setValue(month - 1)
            progress.setLabelText(f"Przetwarzanie miesiąca: {year}-{month:02d}...")
            QApplication.processEvents() # Odświeża interfejs w trakcie pętli

            month_str = f"{year}-{month:02d}"
            descriptions = self.db.get_all_descriptions_for_month(month_str)

            # Sumowanie kwot z kolorów
            for html in descriptions:
                if html:
                    total_yellow += self.get_colored_sum(html, COLOR_YELLOW)
                    total_orange += self.get_colored_sum(html, COLOR_ORANGE)
                    total_red += self.get_colored_sum(html, COLOR_RED)

            # Sumowanie statystyk sklepów (niebieskie wyróżnienia)
            for html in descriptions:
                if not html:
                    continue
                doc = QTextDocument()
                doc.setHtml(html)
                cursor = QTextCursor(doc)
                target_color = COLOR_BLUE

                while not cursor.atEnd():
                    fmt = cursor.charFormat()
                    if fmt.background().color().name().lower() == target_color:
                        while not cursor.atEnd():
                            char_fmt = cursor.charFormat()
                            curr_char = doc.characterAt(cursor.position())
                            if char_fmt.background().color().name().lower() == target_color:
                                cursor.movePosition(QTextCursor.NextCharacter, QTextCursor.KeepAnchor)
                            elif curr_char.isspace():
                                cursor.movePosition(QTextCursor.NextCharacter, QTextCursor.KeepAnchor)
                            else:
                                break
                        raw_text = cursor.selectedText()
                        clean_phrase = " ".join(raw_text.replace('\u2029', ' ').split()).upper()
                        if clean_phrase:
                            stats[clean_phrase] = stats.get(clean_phrase, 0) + 1
                        cursor.clearSelection()
                    else:
                        cursor.movePosition(QTextCursor.NextCharacter)

        progress.setValue(12) # Zamykamy pasek postępu

        diff = total_yellow - total_orange
        tax_level = self.db.get_setting('tax_level', '12')
        try:
            tax_rate = float(tax_level) / 100
        except (ValueError, TypeError):
            tax_rate = 0.12
        tax = diff * tax_rate if diff > 0 else 0.0

        REP_YELLOW = "#ffff01"
        REP_ORANGE = "#ffaa01"
        REP_RED = "#e74c3d"
        REP_CYAN = "#55fffe"
        TITLE_GREY = "#E5E5E5"
        COLOR_TAX = "#FF0000"
        COLOR_PROFIT = "#008000"

        margin_setting = self.db.get_setting('store_margin', '20')
        try:
            store_margin = float(margin_setting)
        except (ValueError, TypeError):
            store_margin = 20.0

        if not stats:
            polecenia_sklepow = "Brak poleceń ze sklepów w tym roku."
        else:
            sorted_stats = sorted(stats.items(), key=lambda x: x[1], reverse=True)
            report = ["Podsumowanie prowizji sklepów (roczne):\n"]
            for phrase, count in sorted_stats:
                report.append(f"<span style='background-color: {REP_CYAN}; color: black;'>{phrase}: {count} szt.</span>\n")

            total_blue = sum(stats.values())
            total_margin_val = total_blue * store_margin
            report.append("-" * 40)
            report.append(
                f"\nŁĄCZNIE: <span style='background-color: {REP_CYAN}; color: black;'>{total_blue} szt.</span> | "
                f"KWOTA: <span style='background-color: {REP_CYAN}; color: black;'>{total_margin_val:.2f} zł</span>"
            )
            polecenia_sklepow = "".join(report)

        summary_html = f"""<pre style="font-family: 'Courier New'; font-size: 14px;">
<span style="background-color: {TITLE_GREY}; color: black;">{'/'*40}</span>
<b>Raport roczny:        {year_str}</b>
{'='*40}
Przychody:            <span style="background-color: {REP_YELLOW}; color: black;">{total_yellow:>10.2f} zł</span>
W tym bezgotówkowo:   <span style="background-color: {REP_RED}; color: white;">{total_red:>10.2f} zł</span>

Koszty:               <span style="background-color: {REP_ORANGE}; color: black;">{total_orange:>10.2f} zł</span>
{'-'*40}
ZYSK:                 <span style="background-color: {COLOR_PROFIT}; color: white;">{diff:>10.2f} zł</span>
PODATEK ({int(tax_rate*100)}%):        <span style="background-color: {COLOR_TAX}; color: white;">{tax:>10.2f} zł</span>

{'='*40}
{polecenia_sklepow}
</pre>"""

        dialog_date = QDate(year, 12, 31)
        dialog = EntryDialog(self, current_date=dialog_date)
        dialog.setWindowTitle(f"RAPORT ROCZNY - {year_str}")

        dialog.koszt_input.setValue(round(tax, 2))
        dialog.adres_input.setText(f"RAPORT ROCZNY: {year_str}")
        dialog.opis_input.setHtml(summary_html)

        if dialog.exec():
            data = dialog.get_data()
            last_date_str = f"{year}-12-31"
            report_title = data['adres']
            existing_entries = self.db.get_entries_for_date(last_date_str)

            target_id = None
            for entry in existing_entries:
                if entry[0] == report_title:
                    target_id = entry[4]
                    break

            if target_id:
                confirm = QMessageBox.question(
                    self, "Zduplikowany wpis",
                    f"Raport '{report_title}' dla tego ROKU już istnieje. Czy chcesz go zaktualizować?",
                    QMessageBox.Yes | QMessageBox.No
                )
                if confirm == QMessageBox.Yes:
                    self.db.update_entry(target_id, last_date_str, data['adres'], data['przychod'], data['koszt'], data['opis'])
            else:
                self.db.add_entry(last_date_str, data['adres'], data['przychod'], data['koszt'], data['opis'])

            self.calendar.setSelectedDate(dialog_date)
            self.load_daily_data()
            
            
    def search_entries(self):
        query = self.search_input.text().strip()
        if not query:
            self.load_daily_data()
            return

        rows = self.db.search_by_address(query)  # NOWY DB

        self.date_label.setText(f"Wyniki wyszukiwania dla: '{query}' ({len(rows)} wpisów)")
        self.table.setRowCount(0)
        self.table.blockSignals(True)

        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels(["Data", "Adres", "Przychód", "Koszt", "Opis"])
        self.table.setColumnHidden(0, False)

        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.Interactive)
        header.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(4, QHeaderView.Stretch)

        for i, row in enumerate(rows):
            self.table.insertRow(i)

            item_date = QTableWidgetItem(str(row[5]))
            item_date.setData(Qt.UserRole, row[4])
            self.table.setItem(i, 0, item_date)

            self.table.setItem(i, 1, QTableWidgetItem(str(row[0])))

            item_inc = QTableWidgetItem(f"{row[1]:.2f} zł")
            item_inc.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            self.table.setItem(i, 2, item_inc)

            item_cost = QTableWidgetItem(f"{row[2]:.2f} zł")
            item_cost.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            self.table.setItem(i, 3, item_cost)

            val = row[3]
            label = QLabel()
            label.setText(str(val))
            label.setWordWrap(True)
            label.setContentsMargins(5, 5, 5, 5)
            label.setAttribute(Qt.WA_TransparentForMouseEvents)
            self.table.setCellWidget(i, 4, label)
            self.table.setItem(i, 4, QTableWidgetItem(""))

        self.table.resizeRowsToContents()
        self.table.blockSignals(False)

        total_netto = sum(r[1] - r[2] for r in rows)
        self.label_day_total.setText(f"{total_netto:,.2f} zł".replace(',', ' '))

    def clear_search(self):
        self.search_input.clear()
        self.load_daily_data()

    def refresh_calendar_dots(self):
        events_dict = self.db.get_event_types_by_date()  # NOWY DB
        self.calendar.set_events_by_date(events_dict)

    def check_previous_month_report(self):
        """
        Sprawdza, czy dla poprzedniego miesiąca został wygenerowany raport miesięczny.
        Zapisuje flagę w ustawieniach, aby nie odpytywać bazy wielokrotnie.
        """
        today = QDate.currentDate()
        prev_month_date = today.addMonths(-1)
        prev_month_str = prev_month_date.toString("yyyy-MM")

        # 1. Sprawdzamy, czy w ustawieniach (fladze) mamy już potwierdzenie dla tego miesiąca
        last_checked = self.db.get_setting("last_checked_report_month", "")
        if last_checked == prev_month_str:
            return  # Flaga się zgadza, raport już na pewno jest - przerywamy sprawdzanie

        # 2. Jeśli flaga nie jest ustawiona, sprawdzamy w bazie, czy raport istnieje
        if self.db.is_monthly_report_generated(prev_month_str):
            # Raport istnieje, ale flaga nie była zapisana. Zapisujemy flagę na przyszłość.
            self.db.save_setting("last_checked_report_month", prev_month_str)
            return

        # 3. Jeśli nie ma ani flagi, ani raportu - pokazujemy komunikat
        msg = QMessageBox(self)
        msg.setWindowTitle("Zaległy raport miesięczny")
        msg.setIcon(QMessageBox.Information)
        msg.setText(
            f"<b style='font-size: 15px;'>Brak raportu za poprzedni miesiąc ({prev_month_str})</b>"
        )
        msg.setInformativeText(
            f"Wygląda na to, że nie wygenerowano jeszcze raportu miesięcznego za {prev_month_str}.\n"
            "Czy chcesz wygenerować go teraz?"
        )

        btn_gen = msg.addButton("Wygeneruj teraz", QMessageBox.AcceptRole)
        btn_later = msg.addButton("Przypomnij później", QMessageBox.RejectRole)
        msg.setDefaultButton(btn_gen)

        msg.exec()

        if msg.clickedButton() == btn_gen:
            year = prev_month_date.year()
            month = prev_month_date.month()
            last_day = QDate(year, month, 1).daysInMonth()

            self.calendar.setSelectedDate(QDate(year, month, last_day))
            self.load_daily_data()
            self.calculate_monthly_diff()

            # Gdy użytkownik wygeneruje raport i zapisze, flaga zaktualizuje się
            # przy następnym uruchomieniu/odświeżeniu widoku.
