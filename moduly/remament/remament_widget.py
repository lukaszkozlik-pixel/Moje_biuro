# moduly/remament/remament_widget.py

from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QTableWidget, QLineEdit,
                             QTableWidgetItem, QPushButton, QLabel, QHeaderView,
                             QComboBox, QMessageBox)
from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QColor, QPixmap, QIcon

from .remament_dialog import RemanentEntryDialog
from .generate_pdf import generuj_remanent_pdf

import os

class RemanentModule(QWidget):
    def __init__(self, db_manager):
        super().__init__()
        self.db = db_manager
        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        layout.setContentsMargins(10, 10, 10, 10)

        # PASEK GÓRNY
        top_bar = QHBoxLayout()

        # Sekcja filtrowania (lewa strona)
        self.year_combo = QComboBox()
        for y in range(2024, 2030):
            self.year_combo.addItem(str(y))
        self.year_combo.setCurrentText("2026")
        self.year_combo.currentTextChanged.connect(self.load_data)
        self.year_combo.setMinimumWidth(80)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("🔍 Szukaj towaru...")
        self.search_input.setMinimumWidth(250)
        self.search_input.textChanged.connect(self.filter_table)

        top_bar.addWidget(QLabel("<b>Rok:</b>"))
        top_bar.addWidget(self.year_combo)
        top_bar.addWidget(self.search_input)

        top_bar.addStretch()

        # Sekcja akcji (prawa strona)
        btn_add = QPushButton("➕ Dodaj")
        btn_add.setStyleSheet("background-color: #3498db; color: white; font-weight: bold; padding: 5px 15px;")
        btn_add.clicked.connect(self.open_add_dialog)

        btn_pdf = QPushButton("🖨️ Drukuj PDF")
        btn_pdf.setStyleSheet("background-color: #e67e22; color: white; font-weight: bold; padding: 5px 15px;")
        btn_pdf.clicked.connect(self.eksport_do_pdf)

        top_bar.addWidget(btn_add)

        top_bar.addWidget(btn_pdf)

        layout.addLayout(top_bar)

        # SEKCJA ŚRODKOWA: Tabela
        middle_layout = QHBoxLayout()

        # TABELA
        self.table = QTableWidget()
        self.table.setColumnCount(7)
        
        self.table.setIconSize(QSize(40, 40))
        self.table.verticalHeader().setDefaultSectionSize(46)
        
        self.table.setHorizontalHeaderLabels(["Nazwa towaru", "J.m.", "Cena", "Ilość", "Wartość", "Stan faktyczny", "Nadwyżka/Brak"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Interactive)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.itemDoubleClicked.connect(self.open_edit_dialog)

        self.table.setAlternatingRowColors(True)
        self.table.setStyleSheet("""
            QTableWidget { alternate-background-color: #f2f6f9; border: 1px solid #bdc3c7; }
            QHeaderView::section { background-color: #ecf0f1; font-weight: bold; border: 1px solid #bdc3c7; }
        """)
        middle_layout.addWidget(self.table)

        # PRZYCISKI BOCZNE (Góra/Dół/Usuń)
        side_btns = QVBoxLayout()
        btn_up = QPushButton("▲\nGóra"); btn_up.clicked.connect(lambda: self.move_row(-1))
        btn_down = QPushButton("▼\nDół"); btn_down.clicked.connect(lambda: self.move_row(1))
        btn_del = QPushButton("🗑\nUsuń"); btn_del.clicked.connect(self.delete_item)
        btn_del.setStyleSheet("color: #c0392b; font-weight: bold;")

        side_btns.addWidget(btn_up)
        side_btns.addWidget(btn_down)
        side_btns.addStretch()
        side_btns.addWidget(btn_del)

        middle_layout.addLayout(side_btns)
        layout.addLayout(middle_layout)

        # PODSUMOWANIE NA DOLE
        self.label_total = QLabel("ŁĄCZNA WARTOŚĆ: 0.00 zł")
        self.label_total.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.label_total.setStyleSheet("""
            font-weight: bold;
            font-size: 16px;
            background: #2c3e50;
            color: white;
            padding: 10px;
            border-radius: 4px;
        """)
        layout.addWidget(self.label_total)

        self.load_data()

    # =======================================================
    # POMOCNICZA FUNKCJA: bezpieczna konwersja do float
    # =======================================================
    def safe_float(self, value, default=0.0):
        """Konwertuje wartość na float, chroniąc przed błędami typu/string/None"""
        if value is None:
            return default
        try:
            return float(value)
        except (ValueError, TypeError):
            return default

    def eksport_do_pdf(self):
        rok = self.year_combo.currentText()
        dane = self.db.get_inventory_items(int(rok))
        generuj_remanent_pdf(self, rok, dane)

    def load_data(self):
        year = int(self.year_combo.currentText())
        items = self.db.get_inventory_items(year)
        
        # KLUCZOWA OPTYMALIZACJA: Blokujemy odświeżanie ekranu na czas budowania tabeli (usuwa opóźnienie 1.5s)
        self.table.setUpdatesEnabled(False)
        try:
            self.table.setRowCount(0)
            total = 0.0

            for i, row in enumerate(items):
                # NOWE INDEKSY: 0=id, 1=created_at, 2=year, 3=lp, 4=name, 5=unit, 6=purchase_price, 7=quantity, 8=actual_quantity, 9=value, 10=image_path
                self.table.insertRow(i)

                ilosc = self.safe_float(row[7], 0.0)

                item_nazwa = QTableWidgetItem(str(row[4] or ''))
                item_nazwa.setData(Qt.UserRole, row[0])
                
                image_path = row[10] if len(row) > 10 else ""
                if image_path and os.path.exists(image_path):
                    item_nazwa.setIcon(QIcon(image_path))

                font_nazwy = item_nazwa.font()
                font_nazwy.setPointSize(11)
                font_nazwy.setBold(True)
                item_nazwa.setFont(font_nazwy)

                item_jm = QTableWidgetItem(str(row[5] or ''))
                item_jm.setTextAlignment(Qt.AlignCenter)

                cena = self.safe_float(row[6], 0.0)
                item_cena = QTableWidgetItem(f"{cena:.2f}")
                item_cena.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)

                item_ilosc = QTableWidgetItem(f"{ilosc:.3f}")
                item_ilosc.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)

                wartosc = self.safe_float(row[9], 0.0)
                item_wartosc = QTableWidgetItem(f"{wartosc:.2f}")
                item_wartosc.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)

                stan_fakt = self.safe_float(row[8], 0.0)
                item_stan = QTableWidgetItem(f"{stan_fakt:.3f}")
                item_stan.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)

                r = stan_fakt - ilosc
                r_item = QTableWidgetItem(f"{r:+.3f}")
                r_item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)

                if r > 0:
                    r_item.setForeground(Qt.darkGreen)
                    r_item.setFont(self.get_bold_font())
                elif r < 0:
                    r_item.setForeground(Qt.red)
                    r_item.setFont(self.get_bold_font())

                try:
                    threshold = int(self.db.get_setting('low_stock_threshold', '3'))
                except ValueError:
                    threshold = 3

                if (ilosc <= threshold and ilosc != 0) or (ilosc == 0):
                    warning_bg = QColor("#fff3cd") if ilosc != 0 else QColor("#FFCFCD")
                    for itm in [item_nazwa, item_jm, item_cena, item_ilosc, item_wartosc, item_stan, r_item]:
                        itm.setBackground(warning_bg)
                    if ilosc == 0:
                        item_ilosc.setFont(self.get_bold_font())
                        item_ilosc.setForeground(Qt.black)

                self.table.setItem(i, 0, item_nazwa)
                self.table.setItem(i, 1, item_jm)
                self.table.setItem(i, 2, item_cena)
                self.table.setItem(i, 3, item_ilosc)
                self.table.setItem(i, 4, item_wartosc)
                self.table.setItem(i, 5, item_stan)
                self.table.setItem(i, 6, r_item)

                total += wartosc

            self.label_total.setText(f"ŁĄCZNA WARTOŚĆ SPISU:  {total:,.2f} zł".replace(',', ' '))
        finally:
            # Przywracamy odświeżanie widoku
            self.table.setUpdatesEnabled(True)

        self.filter_table()

    def get_bold_font(self):
        font = self.table.font()
        font.setBold(True)
        return font

    def filter_table(self):
        text = self.search_input.text().lower()
        for i in range(self.table.rowCount()):
            name = self.table.item(i, 0).text().lower()
            self.table.setRowHidden(i, text not in name)

    
    def open_edit_dialog(self, item):
        row = item.row()
        item_id = self.table.item(row, 0).data(Qt.UserRole)
        
        # Pobieramy pełne dane z bazy dla tego wiersza, aby łatwo wyciągnąć image_path
        year = int(self.year_combo.currentText())
        items = self.db.get_inventory_items(year)
        row_data = next((r for r in items if r[0] == item_id), None)
        img_path = row_data[10] if row_data and len(row_data) > 10 else ""
        
        d = RemanentEntryDialog(self)
        d.setWindowModality(Qt.WindowModal)
        d.fill_data({
            "nazwa": self.table.item(row, 0).text(),
            "jedn": self.table.item(row, 1).text(),
            "cena": self.safe_float(self.table.item(row, 2).text(), 0.0),
            "ilosc": self.safe_float(self.table.item(row, 3).text(), 0.0),
            "stan_fakt": self.safe_float(self.table.item(row, 5).text(), 0.0),
            "image_path": img_path
        })
        if d.exec():
            self.db.update_inventory_item(item_id, d.get_data())
            self.load_data()

    def open_add_dialog(self):
        current_row = self.table.currentRow()
        d = RemanentEntryDialog(self)
        d.setWindowModality(Qt.WindowModal)
        if d.exec():
            data = d.get_data()
            data['rok'] = int(self.year_combo.currentText())
            data['lp'] = self.table.rowCount() + 1
            
            # Zapis do bazy i załadowanie
            self.db.add_inventory_item(data)
            self.load_data()
            
            # Pobieramy ID i ustawiamy nowy element zaraz za zaznaczonym wierszem
            ids = [self.table.item(r, 0).data(Qt.UserRole) for r in range(self.table.rowCount())]
            if ids:
                new_item_id = ids.pop() # Nowo dodany element jest na końcu
                
                if current_row != -1:
                    insert_index = current_row + 1
                    ids.insert(insert_index, new_item_id)
                    self.db.update_inventory_lps(ids)
                    self.load_data()
                    self.table.selectRow(insert_index) # Podświetlenie nowego wiersza
                else:
                    # Jeśli nic nie było zaznaczone, trafia na koniec i też go podświetlamy
                    self.table.selectRow(self.table.rowCount() - 1)

    def delete_item(self):
        row = self.table.currentRow()
        if row != -1 and QMessageBox.question(self, "Potwierdzenie", "Czy na pewno chcesz usunąć ten towar?") == QMessageBox.Yes:
            item_id = self.table.item(row, 0).data(Qt.UserRole)
            
            # Usunięcie z bazy i jednokrotne odświeżenie (bez masowego update LPs)
            self.db.delete_inventory_item(item_id)
            self.load_data()

    def move_row(self, direction):
        row = self.table.currentRow()
        if row == -1: 
            return
        
        new_row = row + direction
        if 0 <= new_row < self.table.rowCount():
            # 1. Natychmiastowa zamiana wierszy wizualnie w tabeli (bez ponownego ładowania z bazy)
            for col in range(self.table.columnCount()):
                item1 = self.table.takeItem(row, col)
                item2 = self.table.takeItem(new_row, col)
                self.table.setItem(row, col, item2)
                self.table.setItem(new_row, col, item1)
            
            # 2. Przeniesienie zaznaczenia na nową pozycję
            self.table.selectRow(new_row)
            
            # 3. Zaktualizowanie kolejności w bazie danych w tle
            ids = [self.table.item(r, 0).data(Qt.UserRole) for r in range(self.table.rowCount())]
            self.db.update_inventory_lps(ids)

    def reorder_and_reload(self):
        ids = [self.table.item(r, 0).data(Qt.UserRole) for r in range(self.table.rowCount())]
        self.db.update_inventory_lps(ids)
        self.load_data()
