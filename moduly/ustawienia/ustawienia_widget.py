import os
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel,
                               QPushButton, QMessageBox, QSpinBox,
                               QDoubleSpinBox,
                               QTableWidget, QTableWidgetItem, QHeaderView,
                               QFrame, QGroupBox, QLineEdit, QFileDialog,
                               QScrollArea)
from PySide6.QtCore import Signal
from style import MODULE_STYLE
from app_config import get_db_path, set_db_path


class UstawieniaModule(QWidget):
    settings_changed = Signal()
    links_changed = Signal()

    def __init__(self, db_manager):
        super().__init__()
        self.setStyleSheet(MODULE_STYLE)
        self.db = db_manager
        self.init_ui()

    def _get_notes_path(self, db_path):
        """Pomocnicza funkcja wyliczająca ścieżkę notatek w tym samym folderze co baza."""
        return os.path.join(os.path.dirname(os.path.abspath(db_path)), "notatki_desktop.json")

    def init_ui(self):
        # 1. Główny layout widgetu (zawiera tylko pole przewijania)
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)

        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setFrameShape(QScrollArea.NoFrame)

        # 2. Kontener wewnętrzny, na którym lądują wszystkie elementy formularza
        container_widget = QWidget()
        layout = QVBoxLayout(container_widget)
        layout.setContentsMargins(20, 20, 20, 20)

        def add_separator():
            line = QFrame()
            line.setFrameShape(QFrame.HLine)
            line.setFrameShadow(QFrame.Sunken)
            line.setStyleSheet("background-color: #dcdde1; margin: 10px 0;")
            layout.addWidget(line)


        # ==========================================
        # SEKCJA BAZY DANYCH I LOKALIZACJI
        # ==========================================
        layout.addWidget(QLabel("<h2>Informacje o Bazie Danych i Plikach</h2>"))

        self.lbl_db_path = QLabel(f"Lokalizacja bazy: <b>{self.db.db_path}</b>")
        self.lbl_db_path.setStyleSheet("color: #27ae60; padding: 10px; background-color: #e8f5e9; border-radius: 4px;")
        self.lbl_db_path.setWordWrap(True)
        layout.addWidget(self.lbl_db_path)

        notes_path = self._get_notes_path(self.db.db_path)
        self.lbl_notes_path = QLabel(f"Lokalizacja notatek: <b>{notes_path}</b>")
        self.lbl_notes_path.setStyleSheet("color: #2980b9; padding: 10px; background-color: #ebf5fb; border-radius: 4px;")
        self.lbl_notes_path.setWordWrap(True)
        layout.addWidget(self.lbl_notes_path)

        btn_change_db_dir = QPushButton("📂 Zmień lub wskaż bazę danych")
        btn_change_db_dir.setFixedHeight(35)
        btn_change_db_dir.clicked.connect(self._select_db_file)
        layout.addWidget(btn_change_db_dir)

        layout.addSpacing(10)

        group = QGroupBox("Bezpieczeństwo — Zmiana hasła")
        layout_new_password = QVBoxLayout(group)

        self.edit_current_pass = QLineEdit()
        self.edit_current_pass.setEchoMode(QLineEdit.Password)
        self.edit_current_pass.setPlaceholderText("Aktualne hasło...")

        self.edit_new_pass = QLineEdit()
        self.edit_new_pass.setEchoMode(QLineEdit.Password)
        self.edit_new_pass.setPlaceholderText("Nowe hasło...")

        self.edit_confirm_pass = QLineEdit()
        self.edit_confirm_pass.setEchoMode(QLineEdit.Password)
        self.edit_confirm_pass.setPlaceholderText("Powtórz nowe hasło...")

        btn_change_pass = QPushButton("Zmień hasło bazy")
        btn_change_pass.setFixedHeight(35)
        btn_change_pass.clicked.connect(self._change_password_clicked)

        layout_new_password.addWidget(QLabel("Wpisz aktualne oraz nowe hasło dostępu:"))
        layout_new_password.addWidget(self.edit_current_pass)
        layout_new_password.addWidget(self.edit_new_pass)
        layout_new_password.addWidget(self.edit_confirm_pass)
        layout_new_password.addWidget(btn_change_pass)

        layout.addWidget(group)
        layout.addSpacing(20)

        add_separator()
        
        # ==========================================
        # SEKCJA SYNCTHING / KALENDARZ MOBILNY
        # ==========================================
        layout.addWidget(QLabel("<h2>Syncthing & Kalendarz</h2>"))

        saved_syncthing = self.db.get_setting('syncthing_folder', 'Brak wybranego folderu')
        self.lbl_syncthing_path = QLabel(f"Folder Syncthing: <b>{saved_syncthing}</b>")
        self.lbl_syncthing_path.setStyleSheet("color: #8e44ad; padding: 10px; background-color: #f4ecf7; border-radius: 4px;")
        self.lbl_syncthing_path.setWordWrap(True)
        layout.addWidget(self.lbl_syncthing_path)

        btn_select_syncthing = QPushButton("📁 Wskaż folder Syncthing...")
        btn_select_syncthing.setFixedHeight(35)
        btn_select_syncthing.clicked.connect(self._select_syncthing_dir)
        layout.addWidget(btn_select_syncthing)

        layout.addSpacing(20)
        add_separator()

        # ==========================================
        # SEKCJA DZIENNIK
        # ==========================================

        layout.addWidget(QLabel("<h2>Dziennik Prac</h2>"))

        margin_layout = QHBoxLayout()
        margin_layout.addWidget(QLabel("<b>Prowizja za polecenie ze sklepu (zł):</b>"))

        self.spin_margin = QDoubleSpinBox()
        self.spin_margin.setRange(0.0, 1000.0)
        self.spin_margin.setSingleStep(1.0)
        self.spin_margin.setDecimals(2)
        self.spin_margin.setSuffix(" zł")
        self.spin_margin.setFixedWidth(100)

        saved_margin = self.db.get_setting('store_margin', '20.00')
        try:
            self.spin_margin.setValue(float(saved_margin))
        except (ValueError, TypeError):
            self.spin_margin.setValue(20.0)

        self.spin_margin.valueChanged.connect(
            lambda val: self.update_config_value('store_margin', f"{val:.2f}")
        )

        margin_layout.addWidget(self.spin_margin)
        margin_layout.addStretch()

        layout.addLayout(margin_layout)
        layout.addSpacing(20)

        add_separator()

        # ==========================================
        # SEKCJA REMANENT
        # ==========================================
        layout.addWidget(QLabel("<h2>Remanent</h2>"))

        stock_layout = QHBoxLayout()
        stock_layout.addWidget(QLabel("<b>Próg alarmowy małej ilości towaru (Remanent):</b>"))

        self.spin_stock = QSpinBox()
        self.spin_stock.setRange(0, 100)
        self.spin_stock.setFixedWidth(80)

        saved_threshold = self.db.get_setting('low_stock_threshold', '3')
        try:
            self.spin_stock.setValue(int(saved_threshold))
        except (ValueError, TypeError):
            self.spin_stock.setValue(3)

        self.spin_stock.valueChanged.connect(lambda val: self.update_config_value('low_stock_threshold', val))

        stock_layout.addWidget(self.spin_stock)
        stock_layout.addStretch()

        layout.addLayout(stock_layout)
        layout.addSpacing(20)

        add_separator()

        # ==========================================
        # SEKCJA WYCENA
        # ==========================================
        layout.addWidget(QLabel("<h2>Wycena</h2>"))

        tax_layout = QHBoxLayout()
        tax_layout.addWidget(QLabel("<b>Domyślna stawka podatku (%):</b>"))

        self.spin_tax = QSpinBox()
        self.spin_tax.setRange(0, 100)
        self.spin_tax.setFixedWidth(80)

        saved_tax = self.db.get_setting('tax_level', '12')
        try:
            self.spin_tax.setValue(int(saved_tax))
        except (ValueError, TypeError):
            self.spin_tax.setValue(12)

        self.spin_tax.valueChanged.connect(lambda val: self.update_config_value('tax_level', val))

        tax_layout.addWidget(self.spin_tax)
        tax_layout.addWidget(QLabel("<b> PROC.</b>"))
        tax_layout.addStretch()

        layout.addLayout(tax_layout)
        layout.addSpacing(20)

        add_separator()

        # ==========================================
        # SEKCJA LINKI WWW
        # ==========================================
        layout.addWidget(QLabel("<h2>Linki WWW (Menu Boczne)</h2>"))

        self.links_table = QTableWidget()
        self.links_table.setColumnCount(2)
        self.links_table.setHorizontalHeaderLabels(["Nazwa przycisku", "Adres URL"])
        self.links_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        layout.addWidget(self.links_table)

        btn_links_layout = QHBoxLayout()

        btn_add_link = QPushButton("➕ Dodaj link")
        btn_add_link.clicked.connect(self.add_link_row)

        btn_del_link = QPushButton("➖ Usuń zaznaczone")
        btn_del_link.clicked.connect(self.remove_link_row)

        btn_save_links = QPushButton("💾 Zapisz linki")
        btn_save_links.setStyleSheet("background-color: #2ecc71; color: white; font-weight: bold;")
        btn_save_links.clicked.connect(self.save_links)

        btn_links_layout.addWidget(btn_add_link)
        btn_links_layout.addWidget(btn_del_link)
        btn_links_layout.addWidget(btn_save_links)
        layout.addLayout(btn_links_layout)

        self.load_links_to_table()

        layout.addStretch()
        
        scroll_area.setWidget(container_widget)
        main_layout.addWidget(scroll_area)

    # ==========================================
    # --- METODY DO OBSŁUGI LOKALIZACJI BAZY ---
    # ==========================================

    def _select_db_file(self):
        """Udostępnia użytkownikowi możliwość wyboru pliku bazy lub folderu Syncthing."""
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Wskaż lub utwórz plik bazy danych (np. core.db)",
            self.db.db_path,
            "Bazy SQLite/SQLCipher (*.db *.sqlite);;Wszystkie pliki (*)",
            options=QFileDialog.DontConfirmOverwrite  # <-- DODANA FLAGA
        )

        if file_path:
            set_db_path(file_path)
            self.lbl_db_path.setText(f"Lokalizacja bazy: <b>{file_path}</b>")
            self.lbl_notes_path.setText(f"Lokalizacja notatek: <b>{self._get_notes_path(file_path)}</b>")
            QMessageBox.information(
                self,
                "Zmiana lokalizacji bazy",
                "Ścieżka do bazy danych została zaktualizowana.\n\n"
                "Zrestartuj aplikację, aby otworzyć bazę z nowej lokalizacji."
            )
    
    # ==========================================
    # --- METODY DO syncthing i kalendarza ---
    # ==========================================
      
    def _select_syncthing_dir(self):
        """Udostępnia użytkownikowi możliwość wyboru folderu Syncthing dla kalendarza mobilnego."""
        current_path = self.db.get_setting('syncthing_folder', os.path.expanduser("~"))
        
        dir_path = QFileDialog.getExistingDirectory(self, "Wybierz folder Syncthing", current_path)
        
        if dir_path:
            # Zapisujemy ścieżkę w tabeli settings w bazie danych
            self.db.save_setting('syncthing_folder', dir_path)
            self.lbl_syncthing_path.setText(f"Folder Syncthing: <b>{dir_path}</b>")
            
            QMessageBox.information(
                self,
                "Zapisano folder Syncthing",
                f"Ścieżka została pomyślnie zaktualizowana:\n{dir_path}"
            )
            self.settings_changed.emit()
            
            
    # ==========================================
    # --- METODY DO OBSŁUGI LINKÓW WWW ---
    # ==========================================

    def load_links_to_table(self):
        links = self.db.load_web_links()
        self.links_table.setRowCount(0)
        for row, (name, url) in enumerate(links):
            self.links_table.insertRow(row)
            self.links_table.setItem(row, 0, QTableWidgetItem(name))
            self.links_table.setItem(row, 1, QTableWidgetItem(url))

    def add_link_row(self):
        row = self.links_table.rowCount()
        self.links_table.insertRow(row)
        self.links_table.setItem(row, 0, QTableWidgetItem(" Nowy link"))
        self.links_table.setItem(row, 1, QTableWidgetItem("https://"))

    def remove_link_row(self):
        rows = sorted(set(index.row() for index in self.links_table.selectedIndexes()), reverse=True)
        for row in rows:
            self.links_table.removeRow(row)

    def save_links(self):
        new_links = []
        for row in range(self.links_table.rowCount()):
            name_item = self.links_table.item(row, 0)
            url_item = self.links_table.item(row, 1)
            if name_item and url_item and name_item.text().strip() and url_item.text().strip():
                new_links.append([name_item.text(), url_item.text()])

        self.db.save_web_links(new_links)

        self.links_changed.emit()
        QMessageBox.information(self, "Zapisano", "Zmiany zostały zapisane w bazie danych.")

    # ==========================================
    # --- METODY DO OBSŁUGI USTAWIEŃ ---
    # ==========================================

    def update_config_value(self, key, value):
        self.db.save_setting(key, value)
        self.settings_changed.emit()

    def _change_password_clicked(self):
        curr_p = self.edit_current_pass.text()
        new_p1 = self.edit_new_pass.text()
        new_p2 = self.edit_confirm_pass.text()

        if not curr_p:
            QMessageBox.warning(self, "Błąd", "Podaj aktualne hasło!")
            return

        if not new_p1:
            QMessageBox.warning(self, "Błąd", "Nowe hasło nie może być puste!")
            return

        if new_p1 != new_p2:
            QMessageBox.warning(self, "Błąd", "Nowe hasła nie są identyczne!")
            return

        reply = QMessageBox.question(
            self, "Potwierdzenie",
            "Czy na pewno chcesz zmienić hasło do bazy danych?",
            QMessageBox.Yes | QMessageBox.No
        )

        if reply == QMessageBox.Yes:
            try:
                self.db.change_password(curr_p, new_p1)
                QMessageBox.information(self,
                        "Sukces",
                        "Hasło bazy zostało zmienione!\nMożesz kontynuować pracę z aplikacją. Przy następnym uruchomieniu użyj nowego hasła."
                )
                self.edit_current_pass.clear()
                self.edit_new_pass.clear()
                self.edit_confirm_pass.clear()
            except ValueError as ve:
                QMessageBox.warning(self, "Błąd weryfikacji", str(ve))
            except Exception as e:
                QMessageBox.critical(self, "Błąd", f"Nie udało się zmienić hasła: {e}")
