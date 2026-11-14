# moduly/wycena/wycena_widget.py

from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QTableWidget, QTableWidgetItem,
                             QPushButton, QHeaderView, QTextEdit, QLabel, QTabWidget, QMessageBox,
                             QGroupBox, QFrame, QApplication, QMenu)

from PySide6.QtCore import Qt, Signal
import json
from style import MAIN_STYLE
from .wycena_dialog import WycenaDialog
from .generate_wycena_pdf import generuj_wycena_pdf


class WycenaModule(QWidget):
    settings_changed = Signal(float)

    def __init__(self, db_manager):
        super().__init__()
        self.db = db_manager
        self.active_archive_id = None  # Śledzi czy wycena pochodzi z archiwum

        tax_str = self.db.get_setting('tax_level', '12')
        try:
            self.tax = int(float(tax_str))
        except (ValueError, TypeError):
            self.tax = 12

        self.settings_changed.connect(self.update_tax_setting)
        self.setup_ui()
        self.load_current()

    def update_tax_setting(self, new_tax):
        self.tax = int(new_tax)
        self.load_current()

    def setup_ui(self):
        self.setStyleSheet(MAIN_STYLE)
        layout = QVBoxLayout(self)
        self.tabs = QTabWidget()

        self.tab_k = QWidget()
        layout_k = QVBoxLayout(self.tab_k)
        layout_k.setSpacing(10)

        top_panel = QHBoxLayout()

        group_klient = QGroupBox("Dane Odbiorcy (Klient)")
        klient_layout = QVBoxLayout(group_klient)
        self.edit_adres = QTextEdit()
        self.edit_adres.setPlaceholderText("Wprowadź dane klienta (Nazwa, Adres, NIP)...")
        self.edit_adres.setMaximumHeight(80)
        klient_layout.addWidget(self.edit_adres)

        top_panel.addWidget(group_klient, stretch=3)

        group_akcje = QGroupBox("Generowanie")
        akcje_layout = QVBoxLayout(group_akcje)
        b_pdf = QPushButton("💾 Zapisz jako PDF")
        b_pdf.setMinimumHeight(35)
        b_pdf.clicked.connect(self.to_pdf)

        b_Archiwum = QPushButton("🖨️ Zapisz do Archywum")
        b_Archiwum.setMinimumHeight(35)
        b_Archiwum.clicked.connect(self.to_archive)

        akcje_layout.addWidget(b_pdf)
        akcje_layout.addWidget(b_Archiwum)
        top_panel.addWidget(group_akcje, stretch=1)

        layout_k.addLayout(top_panel)

        group_tabela = QGroupBox("Pozycje wyceny")
        tabela_layout = QVBoxLayout(group_tabela)

        toolbar = QHBoxLayout()
        b_add = QPushButton("➕ Dodaj nową pozycję")
        b_add.setStyleSheet("background-color: #27ae60; color: white; font-weight: bold; padding: 5px 15px;")
        b_add.clicked.connect(self.add_item)

        b_up = QPushButton("🔼 W górę")
        b_up.clicked.connect(lambda: self.move_row(-1))
        b_dn = QPushButton("🔽 W dół")
        b_dn.clicked.connect(lambda: self.move_row(1))

        b_clr = QPushButton("🗑️ Wyczyść wszystko")
        b_clr.setStyleSheet("color: #FFFFFF;")
        b_clr.clicked.connect(self.clear_current)

        toolbar.addWidget(b_add)
        toolbar.addStretch()
        toolbar.addWidget(b_up)
        toolbar.addWidget(b_dn)
        toolbar.addWidget(b_clr)
        tabela_layout.addLayout(toolbar)

        self.table = QTableWidget()
        self.table.setColumnCount(7)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setHorizontalHeaderLabels(["Nazwa / Opis", "Cena Zakupu", "Cena Jedn.", "Ilość", "Wartość", "Uwagi", "Akcje"])

        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(4, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(5, QHeaderView.Stretch)
        header.setSectionResizeMode(6, QHeaderView.Fixed)
        self.table.setColumnWidth(6, 100)
        self.table.setSelectionBehavior(QHeaderView.SelectRows)
        self.table.setAlternatingRowColors(True)

        self.table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self.show_context_menu)
        self.table.itemDoubleClicked.connect(self.copy_on_double_click)

        tabela_layout.addWidget(self.table)
        layout_k.addWidget(group_tabela, stretch=1)

        summary_frame = QFrame()
        summary_frame.setStyleSheet("background-color: #ffffff; border: 1px solid #dcdde1; border-radius: 5px; padding: 10px;")
        stats_layout = QVBoxLayout(summary_frame)

        self.label_suma = QLabel("WARTOŚĆ OFERTY (BRUTTO): 0.00 zł")
        self.label_podatek = QLabel("PODATEK od marży: 0.00 zł")
        self.label_zysk = QLabel("ZYSK NETTO: 0.00 zł")

        self.label_suma.setStyleSheet("font-weight: bold; font-size: 14px; color: #34495e;")
        self.label_podatek.setStyleSheet("font-weight: bold; font-size: 14px; color: #e74c3c;")
        self.label_zysk.setStyleSheet("font-weight: bold; font-size: 18px; color: #27ae60; margin-top: 5px; padding-top: 5px; border-top: 1px solid #ecf0f1;")

        stats_layout.addWidget(self.label_suma, alignment=Qt.AlignRight)
        stats_layout.addWidget(self.label_podatek, alignment=Qt.AlignRight)
        stats_layout.addWidget(self.label_zysk, alignment=Qt.AlignRight)

        layout_k.addWidget(summary_frame)

        self.tab_a = QWidget()
        layout_a = QVBoxLayout(self.tab_a)

        self.archive_table = QTableWidget()
        self.archive_table.setColumnCount(4)
        self.archive_table.setAlternatingRowColors(True)
        self.archive_table.setHorizontalHeaderLabels(["Data utworzenia", "Dane Klienta", "Wartość Całkowita", "Opcje"])
        self.archive_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        layout_a.addWidget(self.archive_table)

        self.tabs.addTab(self.tab_k, "Kreator Wycen")
        self.tabs.addTab(self.tab_a, "Archiwum Wycen")
        layout.addWidget(self.tabs)

        self.tabs.currentChanged.connect(self.on_tab_changed)

    def on_tab_changed(self, idx):
        if idx == 0:
            self.load_current()
        elif idx == 1:
            self.refresh_archive(idx)

    def show_context_menu(self, pos):
        item = self.table.itemAt(pos)
        if item is None:
            return

        menu = QMenu(self)
        menu.setStyleSheet("""
            QMenu { background-color: white; border: 1px solid #bdc3c7; }
            QMenu::item { padding: 5px 20px; }
            QMenu::item:selected { background-color: #3498db; color: white; }
        """)

        copy_action = menu.addAction("📋 Skopiuj tekst z tej komórki")
        action = menu.exec(self.table.viewport().mapToGlobal(pos))
        if action == copy_action:
            self.copy_text_to_clipboard(item.text())

    def copy_on_double_click(self, item):
        if item.column() in [0, 1, 5]:
            self.copy_text_to_clipboard(item.text())

    def copy_text_to_clipboard(self, text):
        if not text or not text.strip():
            return
        clipboard = QApplication.clipboard()
        clipboard.setText(text)

    def create_right_aligned_item(self, text):
        item = QTableWidgetItem(str(text))
        item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
        return item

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

    def load_current(self):
        items = self.db.get_valuation_items()
        self.table.setRowCount(0)
        total_sprzedaz = 0.0
        total_zakup = 0.0
        STAWKA_PODATKU = (self.tax / 100)

        for i, r in enumerate(items):
            # NOWE INDEKSY: 0=id, 1=created_at, 2=client_data, 3=item_name, 4=purchase_price, 5=margin, 6=sale_price, 7=quantity, 8=total_value, 9=notes, 10=position_order
            c_zakupu_jedn = self.safe_float(r[4], 0.0)  # purchase_price (BYŁO: r[2])
            c_sprzedazy_jedn = self.safe_float(r[6], 0.0)  # sale_price (BYŁO: r[4])
            qty = self.safe_float(r[7], 0.0)  # quantity (BYŁO: r[5])
            wartosc_sprzedazy = self.safe_float(r[8], 0.0)  # total_value (BYŁO: r[6])

            self.table.insertRow(i)

            name_item = QTableWidgetItem(str(r[3] or ''))  # item_name (BYŁO: r[1])
            name_item.setData(Qt.UserRole, r[0])
            self.table.setItem(i, 0, name_item)

            self.table.setItem(i, 1, self.create_right_aligned_item(f"{c_zakupu_jedn:.2f} zł"))
            self.table.setItem(i, 2, self.create_right_aligned_item(f"{c_sprzedazy_jedn:.2f} zł"))
            self.table.setItem(i, 3, self.create_right_aligned_item(f"{qty:.2f}"))
            self.table.setItem(i, 4, self.create_right_aligned_item(f"{wartosc_sprzedazy:.2f} zł"))
            self.table.setItem(i, 5, QTableWidgetItem(str(r[9] or '')))  # notes (BYŁO: r[7])

            box = QWidget()
            box_l = QHBoxLayout(box)
            box_l.setContentsMargins(0, 0, 0, 0)
            box_l.setSpacing(5)

            b_edit = QPushButton("✎")
            b_edit.setToolTip("Edytuj pozycję")
            b_edit.setFixedSize(30, 30)
            b_edit.clicked.connect(lambda ch=False, idx=r[0]: self.edit_item(idx))

            b_del = QPushButton("✕")
            b_del.setToolTip("Usuń pozycję")
            b_del.setFixedSize(30, 30)
            b_del.setStyleSheet("color: red;")
            b_del.clicked.connect(lambda ch=False, idx=r[0]: self.delete_item(idx))

            box_l.addWidget(b_edit)
            box_l.addWidget(b_del)
            box_l.setAlignment(Qt.AlignCenter)
            self.table.setCellWidget(i, 6, box)

            total_sprzedaz += wartosc_sprzedazy
            total_zakup += (c_zakupu_jedn * qty)

        marza_brutto = total_sprzedaz - total_zakup
        podatek = max(0, marza_brutto * STAWKA_PODATKU)
        zysk_netto = marza_brutto - podatek

        procent_str = f"{self.tax}%"
        self.label_suma.setText(f"WARTOŚĆ OFERTY (BRUTTO): {total_sprzedaz:,.2f} zł".replace(',', ' '))
        self.label_podatek.setText(f"PODATEK ({procent_str} od marży): {podatek:,.2f} zł".replace(',', ' '))
        self.label_zysk.setText(f"ZYSK NETTO: {zysk_netto:,.2f} zł".replace(',', ' '))

    def refresh_archive(self, idx):
        if idx != 1:
            return
        items = self.db.get_valuation_archive()
        self.archive_table.setRowCount(0)
        self.archive_table.setColumnWidth(3, 160)
        for i, r in enumerate(items):
            # POPRAWIONE INDEKSY z valuations_archive:
            # 0=id, 1=created_at, 2=archive_date, 3=client_address, 4=items_json, 5=total_value
            self.archive_table.insertRow(i)
            self.archive_table.setItem(i, 0, QTableWidgetItem(str(r[2] or '')))  # archive_date
            self.archive_table.setItem(i, 1, QTableWidgetItem(str(r[3] or '').split('\n')[0]))  # client_address

            total_value = self.safe_float(r[5], 0.0)  # total_value
            self.archive_table.setItem(i, 2, self.create_right_aligned_item(f"{total_value:.2f} zł"))

            box = QWidget()
            bl = QHBoxLayout(box)
            bl.setContentsMargins(2, 2, 2, 2)
            b_res = QPushButton("Przywróć")
            b_res.clicked.connect(lambda ch=False, data=r: self.restore_arch(data))
            b_rem = QPushButton("Usuń")
            b_rem.clicked.connect(lambda ch=False, i_id=r[0]: self.del_arch(i_id))
            bl.addWidget(b_res)
            bl.addWidget(b_rem)
            self.archive_table.setCellWidget(i, 3, box)

    def restore_arch(self, r):
        if QMessageBox.question(self, "?", "Przywrócić ofertę?") == QMessageBox.Yes:
            self.db.delete_all_valuation_current()
            self.active_archive_id = r[0]  # Zapamiętujemy ID z archiwum
            self.edit_adres.setText(str(r[3] or ''))
            try:
                towary = json.loads(r[4]) if r[4] else []
            except (json.JSONDecodeError, TypeError):
                towary = []

            for i, t in enumerate(towary):
                self.db.add_valuation_item({
                                    'nazwa': t.get('n', ''),
                                    'zakup': self.safe_float(t.get('z', 0), 0.0),
                                    'marza': 0,
                                    'cena_j': self.safe_float(t.get('c', 0), 0.0),
                                    'ilosc': self.safe_float(t.get('i', 0), 0.0),
                                    'wartosc': self.safe_float(t.get('w', 0), 0.0),
                                    'uwagi': str(t.get('u', '') or ''),
                                    'pozycja': i
                                })
        self.load_current()
        self.tabs.setCurrentIndex(0)

    def del_arch(self, idx):
        self.db.delete_from_valuation_archive(idx)
        self.refresh_archive(1)

    def to_pdf(self):
        dane = []
        for i in range(self.table.rowCount()):
            c = self.safe_float(self.table.item(i, 2).text().replace(" zł", "").replace(" ", "").replace(",", "."), 0.0)
            q = self.safe_float(self.table.item(i, 3).text().replace(" ", "").replace(",", "."), 0.0)
            w = self.safe_float(self.table.item(i, 4).text().replace(" zł", "").replace(" ", "").replace(",", "."), 0.0)
            dane.append({
                'n': self.table.item(i, 0).text(),
                'c': c,
                'i': q,
                'w': w,
                'u': self.table.item(i, 5).text() if self.table.item(i, 5) else ''
            })

        if not dane:
            return

        generuj_wycena_pdf(self, dane, self.edit_adres.toPlainText())

    def to_archive(self):
        dane = []
        items = self.db.get_valuation_items()
        total_s = 0
        for r in items:
            dane.append({
                'n': str(r[3] or ''),
                'z': self.safe_float(r[4], 0.0),
                'c': self.safe_float(r[6], 0.0),
                'i': self.safe_float(r[7], 0.0),
                'w': self.safe_float(r[8], 0.0),
                'u': str(r[9] or '')
            })
            total_s += self.safe_float(r[8], 0.0)

        items_json_str = json.dumps(dane)
        adres_tekst = self.edit_adres.toPlainText()

        # Jeśli wycena była przywrócona z archiwum, pytamy co zrobić
        if self.active_archive_id is not None:
            msg = QMessageBox(self)
            msg.setWindowTitle("Zapis do archiwum")
            msg.setText("Ta wycena została przywrócona z archiwum.")
            msg.setInformativeText("Czy chcesz zaktualizować istniejący wpis w archiwum, czy zapisać jako nowy?")
            
            btn_update = msg.addButton("Zaktualizuj obecny", QMessageBox.AcceptRole)
            btn_new = msg.addButton("Zapisz jako nowy", QMessageBox.ActionRole)
            btn_cancel = msg.addButton("Anuluj", QMessageBox.RejectRole)
            msg.exec()

            if msg.clickedButton() == btn_update:
                self.db.update_valuation_in_archive(self.active_archive_id, adres_tekst, items_json_str, total_s)
                QMessageBox.information(self, "Sukces", "Zaktualizowano wpis w archiwum.")
                self.refresh_archive(1)
                return
            elif msg.clickedButton() == btn_cancel:
                return
            # Jeśli kliknięto "Zapisz jako nowy", kod leci niżej i tworzy nowy rekord

        # Standardowy zapis jako nowy wpis
        self.db.save_valuation_to_archive(adres_tekst, items_json_str, total_s)
        self.active_archive_id = None  # Po zapisaniu przypisujemy jako nowy
        self.refresh_archive(1)
        QMessageBox.information(self, "Sukces", "Oferta została zapisana w archiwum.")

    def move_row(self, direction):
        curr = self.table.currentRow()
        if curr == -1:
            return
        target = curr + direction
        if 0 <= target < self.table.rowCount():
            ids = [self.table.item(i, 0).data(Qt.UserRole) for i in range(self.table.rowCount())]
            ids[curr], ids[target] = ids[target], ids[curr]
            self.db.update_valuation_positions_bulk([(pos, idx) for pos, idx in enumerate(ids)])
            self.load_current()
            self.table.selectRow(target)

    def add_item(self):
        d = WycenaDialog(self, db_manager=self.db)  # 👈 Przekazujemy self.db
        if d.exec():
            vals = d.get_data()
            vals['pozycja'] = self.table.rowCount()
            self.db.add_valuation_item(vals)
        self.load_current()

    def edit_item(self, idx):
        all_items = self.db.get_valuation_items()
        item_data = next((x for x in all_items if x[0] == idx), None)

        if item_data:
            d = WycenaDialog(self, db_manager=self.db)  # 👈 Przekazujemy self.db
            d.fill_data(item_data)
            if d.exec():
                self.db.update_valuation_item(idx, d.get_data())
            self.load_current()
            
    def delete_item(self, idx):
        self.db.delete_valuation_item(idx)
        self.load_current()

    def clear_current(self):
        if QMessageBox.question(self, "?", "Wyczyścić listę?") == QMessageBox.Yes:
            self.db.delete_all_valuation_current()
            self.active_archive_id = None  # Resetujemy ID, to nowa wycena
            self.load_current()
