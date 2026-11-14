from PySide6.QtWidgets import (QWidget, QVBoxLayout, QTableWidget,
                               QLabel, QHBoxLayout, QTableWidgetItem,
                               QHeaderView, QPushButton, QMessageBox,
                               QAbstractItemView, QLineEdit)
from PySide6.QtGui import QFont, QBrush
from PySide6.QtCore import Qt, QDate
from moduly.dziennik.calendar import EventCalendarWidget, get_event_style
from style import MODULE_STYLE

class MobileCalendarModule(QWidget):
    def __init__(self, db_manager):
        super().__init__()
        self.setStyleSheet(MODULE_STYLE)
        self.db = db_manager

        layout = QHBoxLayout(self)
        layout.setContentsMargins(15, 15, 15, 15)
        layout.setSpacing(20)

        # LEWA STRONA: Kalendarz poglądowy
        left_layout = QVBoxLayout()
        self.calendar = EventCalendarWidget()
        self.calendar.setFirstDayOfWeek(Qt.Monday)
        self.calendar.setMaximumHeight(280)
        self.calendar.setGridVisible(True)
        self.calendar.clicked.connect(self.load_day_events)
        left_layout.addWidget(self.calendar)
        
        # 2. Legenda kropek
        legend_layout = QHBoxLayout()
        legend_layout.setContentsMargins(0, 0, 0, 0)
        legend_items = [
            ("#e67e22", "Służbowe"),
            ("#2980b9", "Prywatne"),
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
        left_layout.addWidget(self.btn_today)
        
        left_layout.addStretch()
        
        # Przycisk synchronizacji z plikiem z Syncthing
        self.btn_sync = QPushButton("🔄 Odśwież / Synchronizuj z Syncthing")
        self.btn_sync.setStyleSheet("padding: 10px; font-weight: bold; background-color: #3498db; color: white; border-radius: 4px;")
        self.btn_sync.clicked.connect(lambda: self.sync_from_syncthing_folder(silent=False))
        left_layout.addWidget(self.btn_sync)

        layout.addLayout(left_layout, 1)

        # PRAWA STRONA: Wyszukiwanie + Tabela zdarzeń
        right_layout = QVBoxLayout()
        right_layout.setSpacing(12)

        # Pasek narzędziowy: Data i Szukanie (wzór z dziennika)
        top_right_bar = QHBoxLayout()
        self.date_label = QLabel()
        self.date_label.setStyleSheet("font-size: 18px; font-weight: bold; color: #2c3e50;")
        top_right_bar.addWidget(self.date_label)
        top_right_bar.addStretch()

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("🔍 Szukaj w tytule / adresie / opisie...")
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
        right_layout.addLayout(top_right_bar)

        self.table = QTableWidget()
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setAlternatingRowColors(True)
        self.table.setWordWrap(True)  
        self.table.setHorizontalScrollMode(QAbstractItemView.ScrollPerPixel)
        table_font = QFont()
        table_font.setPointSize(15)
        self.table.setFont(table_font)

        self.table.setStyleSheet("""
            QTableWidget {
                alternate-background-color: #f4f6f7;
                border: 1px solid #bdc3c7;
                font-size: 15pt;
            }
            QHeaderView::section {
                background-color: #ecf0f1;
                font-weight: bold;
                font-size: 15pt;
                padding: 6px;
            }
            QTableWidget::item {
                padding: 10px;
            }
        """)
        
        right_layout.addWidget(self.table, 1)
        layout.addLayout(right_layout, 2)

        # Inicjalizacja widoku
        self.sync_from_syncthing_folder(silent=True)
        self.go_to_today()

    def go_to_today(self):
        self.calendar.setSelectedDate(QDate.currentDate())
        self.load_day_events()

    def sync_from_syncthing_folder(self, silent=False):
        import os
        
        syncthing_folder = self.db.get_setting('syncthing_folder', '')
        
        if not syncthing_folder or syncthing_folder == 'Brak wybranego folderu' or not os.path.exists(syncthing_folder):
            if not silent:
                QMessageBox.warning(
                    self, 
                    "Brak skonfigurowanego folderu", 
                    "Nie wskazano jeszcze folderu Syncthing!\n\n"
                    "Przejdź do zakładki 🛠️ **Ustawienia**, aby wybrać folder, "
                    "do którego telefon synchronizuje dane."
                )
            return

        json_path = os.path.join(syncthing_folder, "web_asystent_dane.json")

        if not os.path.exists(json_path):
            if not silent:
                QMessageBox.warning(
                    self, 
                    "Brak pliku danych", 
                    f"Wybranego folderu:\n{syncthing_folder}\n\n"
                    "Nie znaleziono pliku 'web_asystent_dane.json'."
                )
            return

        count = self.db.import_mobile_calendar_json(json_path)
        self.refresh_calendar_indicators()
        
        # Jeśli użytkownik nie szuka aktywnie, odśwież widok bieżącego dnia
        if not self.search_input.text().strip():
            self.load_day_events()

        if not silent:
            if count > 0:
                QMessageBox.information(self, "Synchronizacja", f"Pomyślnie zaimportowano {count} nowych wpisów z mobilnego kalendarza!")
            else:
                QMessageBox.information(self, "Synchronizacja", "Wszystkie dane są aktualne. Brak nowych wpisów do zaimportowania.")

    def load_day_events(self):
        # Jeśli trwa wyszukiwanie, nie nadpisuj widoku tabeli zwykłym dniem
        if self.search_input.text().strip():
            return

        date_str = self.calendar.selectedDate().toString("yyyy-MM-dd")
        self.date_label.setText(f"Wpisy z dnia: {date_str}")
        
        rows = self.db.get_mobile_calendar_for_date(date_str)
        
        self.table.setRowCount(0)
        self.table.setColumnCount(4) # Tytuł, Telefon, Opis, Akcja
        self.table.setHorizontalHeaderLabels(["Tytuł / Adres", "Telefon", "Opis / Szczegóły", "Akcja"])
        self.table.setColumnHidden(0, False) # Ukrywamy kolumnę daty, jeśli była widoczna po wyszukiwaniu
        
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeToContents)   # Tytuł / Adres
        header.setSectionResizeMode(1, QHeaderView.ResizeToContents)   # Telefon
        header.setSectionResizeMode(2, QHeaderView.Stretch)            # Opis — rozciąga się
        header.setSectionResizeMode(3, QHeaderView.ResizeToContents)   # Akcja (przycisk)
        header.setStretchLastSection(False)

        for i, row in enumerate(rows):
            self.table.insertRow(i)

            typ = row[4] if len(row) > 4 else "sluzbowy"
            style = get_event_style(typ)

            title_item = QTableWidgetItem(f"{style['icon']} {row[0] or ''}")
            title_item.setForeground(style['fg'])
            self.table.setItem(i, 0, title_item)

            phone_item = QTableWidgetItem(str(row[1] or ''))
            phone_item.setTextAlignment(Qt.AlignCenter | Qt.AlignVCenter)
            phone_item.setForeground(style['fg'])
            self.table.setItem(i, 1, phone_item)

            self.table.setItem(i, 2, QTableWidgetItem(str(row[2] or '')))

            for col in range(3):
                self.table.item(i, col).setBackground(QBrush(style['bg']))

            record_id = row[3]
            btn_del = QPushButton(" X ")
            btn_del.setStyleSheet("background-color: #e74c3c; color: white; border-radius: 3px; padding: 3px 8px;")
            btn_del.clicked.connect(lambda checked=False, rid=record_id: self.delete_mobile_entry(rid))
            
            self.table.setCellWidget(i, 3, btn_del)

        self.table.resizeRowsToContents()

    def search_entries(self):
        query = self.search_input.text().strip()
        if not query:
            self.load_day_events()
            return

        # Zakładamy metodę w `db_manager` wyszukującą w tabeli mobile_calendar. 
        # Jeśli jeszcze jej nie masz, zerknij na notatkę poniżej.
        rows = self.db.search_mobile_calendar(query)  

        self.date_label.setText(f"Wyniki wyszukiwania dla: '{query}' ({len(rows)} wpisów)")
        self.table.setRowCount(0)
        self.table.blockSignals(True)

        # Wyszukiwanie obejmuje też datę, więc dodajemy kolumnę "Data" na początku (indeks 0)
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels(["Data", "Tytuł / Adres", "Telefon", "Opis / Szczegóły", "Akcja"])
        self.table.setColumnHidden(0, False)

        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeToContents)   # Data
        header.setSectionResizeMode(1, QHeaderView.ResizeToContents)   # Tytuł / Adres
        header.setSectionResizeMode(2, QHeaderView.ResizeToContents)   # Telefon
        header.setSectionResizeMode(3, QHeaderView.Stretch)            # Opis
        header.setSectionResizeMode(4, QHeaderView.ResizeToContents)   # Akcja

        for i, row in enumerate(rows):
            self.table.insertRow(i)

            # Załóżmy strukturę: (title, phone, description, id, type, date) - dostosuj indeksy do swojego zapytania SQL
            # Przykład: row[0]=title, row[1]=phone, row[2]=desc, row[3]=id, row[4]=type, row[5]=date
            title_val = row[0]
            phone_val = row[1]
            desc_val = row[2]
            record_id = row[3]
            typ = row[4] if len(row) > 4 else "sluzbowy"
            date_val = row[5] if len(row) > 5 else ""

            style = get_event_style(typ)

            # 0. Data
            date_item = QTableWidgetItem(str(date_val))
            self.table.setItem(i, 0, date_item)

            # 1. Tytuł
            title_item = QTableWidgetItem(f"{style['icon']} {title_val or ''}")
            title_item.setForeground(style['fg'])
            self.table.setItem(i, 1, title_item)

            # 2. Telefon
            phone_item = QTableWidgetItem(str(phone_val or ''))
            phone_item.setTextAlignment(Qt.AlignCenter | Qt.AlignVCenter)
            phone_item.setForeground(style['fg'])
            self.table.setItem(i, 2, phone_item)

            # 3. Opis
            self.table.setItem(i, 3, QTableWidgetItem(str(desc_val or '')))

            # Tło dla komórek tekstowych
            for col in range(4):
                self.table.item(i, col).setBackground(QBrush(style['bg']))

            # 4. Przycisk usuwania
            btn_del = QPushButton(" X ")
            btn_del.setStyleSheet("background-color: #e74c3c; color: white; border-radius: 3px; padding: 3px 8px;")
            btn_del.clicked.connect(lambda checked=False, rid=record_id: self.delete_mobile_entry(rid))
            self.table.setCellWidget(i, 4, btn_del)

        self.table.resizeRowsToContents()
        self.table.blockSignals(False)

    def clear_search(self):
        self.search_input.clear()
        self.load_day_events()

    def delete_mobile_entry(self, record_id):
        if QMessageBox.question(self, "Usuń wpis", "Czy na pewno chcesz usunąć ten wpis z bazy danych?", QMessageBox.Yes | QMessageBox.No) == QMessageBox.Yes:
            with self.db.get_cursor() as cur:
                cur.execute("DELETE FROM mobile_calendar WHERE id = ?", (record_id,))
            self.refresh_calendar_indicators()
            
            if self.search_input.text().strip():
                self.search_entries()
            else:
                self.load_day_events()

    def refresh_calendar_indicators(self):
        events_dict = self.db.get_mobile_event_types_by_date()
        if hasattr(self.calendar, 'set_events_by_date'):
            self.calendar.set_events_by_date(events_dict)

        allday_dict = self.db.get_mobile_allday_events_by_date()
        if hasattr(self.calendar, 'set_allday_by_date'):
            self.calendar.set_allday_by_date(allday_dict)
