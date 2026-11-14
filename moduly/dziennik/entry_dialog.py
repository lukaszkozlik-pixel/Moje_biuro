from PySide6.QtWidgets import (QDialog, QLineEdit, QStyle, QColorDialog,
                               QPushButton, QLabel, QFormLayout, QDoubleSpinBox, QTextEdit,
                               QHBoxLayout, QComboBox, QDateEdit, QFileDialog, QMessageBox)

from PySide6.QtGui import QTextCharFormat, QFont, QColor, QPixmap, QIcon, QPainter, QBrush
from PySide6.QtCore import Qt, QDate
import csv
import os


class EntryDialog(QDialog):
    def __init__(self, parent=None, current_date=None):
        super().__init__(parent)
        self.setWindowTitle("Szczegóły wpisu")
        self.setMinimumWidth(600)
        
        self.initial_date = current_date or QDate.currentDate()
        self.imported_file_path = None  # Przechowuje ścieżkę do zaimportowanego pliku CSV
        
        self.setup_ui()

        # Łączymy zmianę pozycji kursora z aktualizacją stanu przycisków
        self.opis_input.cursorPositionChanged.connect(self.update_format_buttons)
        
        # aktywacja pola ADRES, zamiast daty
        self.adres_input.setFocus()

    def setup_ui(self):
        layout = QFormLayout(self)
        
        self.date_input = QDateEdit()
        self.date_input.setCalendarPopup(True)
        self.date_input.setDate(self.initial_date)
        self.date_input.setDisplayFormat("yyyy-MM-dd")
        self.date_input.setStyleSheet("padding: 4px;")

        self.adres_input = QLineEdit()
        self.przychod_input = QDoubleSpinBox()
        self.przychod_input.setRange(0, 999999)
        self.koszt_input = QDoubleSpinBox()
        self.koszt_input.setRange(0, 999999)

        # --- PASEK NARZĘDZI ---
        toolbar_layout = QHBoxLayout()
        toolbar_layout.setSpacing(4)
        toolbar_layout.setAlignment(Qt.AlignLeft)

        # --- WIERSZ PRESETÓW ---
        presets_layout = QHBoxLayout()
        presets_layout.setSpacing(8)
        presets_layout.setAlignment(Qt.AlignLeft)

        # Przyciski formatowania tekstu
        self.btn_bold = self.create_tool_btn("B", "Pogrubienie", self.toggle_bold, bold=True)
        self.btn_italic = self.create_tool_btn("I", "Kursywa", self.toggle_italic, italic=True)
        self.btn_under = self.create_tool_btn("U", "Podkreślenie", self.toggle_underline, underline=True)

        # Rozmiar czcionki
        self.size_combo = QComboBox()
        self.size_combo.addItems([str(s) for s in [8, 10, 12, 14, 16, 18, 24, 28]])
        self.size_combo.setFixedWidth(50)
        self.size_combo.currentTextChanged.connect(self.change_font_size)

        # PRZYCISKI KOLORÓW
        self.btn_text_color = QPushButton()
        self.btn_text_color.setFixedSize(28, 28)
        self.btn_text_color.setToolTip("Kolor czcionki")
        self.btn_text_color.clicked.connect(lambda: self.choose_color(for_background=False))

        self.btn_bg_color = QPushButton()
        self.btn_bg_color.setFixedSize(28, 28)
        self.btn_bg_color.setToolTip("Kolor tła tekstu")
        self.btn_bg_color.clicked.connect(lambda: self.choose_color(for_background=True))

        self.btn_text_color.setStyleSheet("QPushButton { background-color: #e3f8fa; border: 1px solid #ccc; border-radius: 4px; } QPushButton:hover { background-color: #2980b9; }")
        self.btn_bg_color.setStyleSheet("QPushButton { background-color: #e3f8fa; border: 1px solid #ccc; border-radius: 4px; } QPushButton:hover { background-color: #2980b9; }")
        self.update_color_icon(self.btn_text_color, Qt.black, is_bg=False)
        self.update_color_icon(self.btn_bg_color, Qt.white, is_bg=True)

        # Przycisk czyszczenia formatowania
        self.btn_clear = QPushButton()
        self.btn_clear.setFixedSize(28, 28)
        self.btn_clear.setIcon(self.style().standardIcon(QStyle.SP_DialogDiscardButton))
        self.btn_clear.setToolTip("Wyczyść formatowanie")
        self.btn_clear.clicked.connect(self.clear_formatting)

        color_presets = [
            {"name": "Karta / Blik", "fg": "#ffffff", "bg": "#e74c3c"},
            {"name": "koszt", "fg": "#000000", "bg": "#ffaa00"},
            {"name": "przychód", "fg": "#000000", "bg": "#ffff00"},
            {"name": "Sklep", "fg": "#000000", "bg": "#55ffff"},
            {"name": "Opis", "fg": "#000000", "bg": "#dddcd8"},
            {"name": "ZUS - zdrow.", "fg": "#ffffff", "bg": "#ffaaff"}
        ]

        for preset in color_presets:
            btn = QPushButton(preset["name"])
            btn.setStyleSheet(f"""
                QPushButton {{
                    background-color: {preset['bg']};
                    color: {preset['fg']};
                    border: 1px solid #bdc3c7;
                    border-radius: 4px;
                    font-weight: bold;
                }}
                QPushButton:hover {{
                    border: 2px solid black;
                }}
            """)
            btn.setFixedHeight(18)
            btn.clicked.connect(lambda _, f=preset["fg"], b=preset["bg"]: self.apply_preset(f, b))
            presets_layout.addWidget(btn)

        toolbar_layout.addWidget(self.btn_bold)
        toolbar_layout.addWidget(self.btn_italic)
        toolbar_layout.addWidget(self.btn_under)
        toolbar_layout.addSpacing(5)
        toolbar_layout.addWidget(self.btn_text_color)
        toolbar_layout.addWidget(self.btn_bg_color)
        toolbar_layout.addSpacing(10)
        toolbar_layout.addWidget(QLabel("Rozmiar:"))
        toolbar_layout.addWidget(self.size_combo)
        toolbar_layout.addSpacing(10)
        toolbar_layout.addWidget(self.btn_clear)

        self.opis_input = QTextEdit()
        self.opis_input.setAcceptRichText(True)
        
        layout.addRow("Data wpisu:", self.date_input)
        layout.addRow("Adres:", self.adres_input)
        layout.addRow("Przychód:", self.przychod_input)
        layout.addRow("Koszt:", self.koszt_input)
        layout.addRow("Formatowanie:", toolbar_layout)
        layout.addRow("Typ: ", presets_layout)
        layout.addRow("Opis:", self.opis_input)

        # --- DOLNY PANEL PRZYCISKÓW (Anuluj | Import CSV | Zapisz wpis) ---
        button_layout = QHBoxLayout()

        self.btn_cancel = QPushButton("Anuluj")
        self.btn_cancel.setStyleSheet("height: 35px; background-color: #DC4149; border: 1px solid #bdc3c7; border-radius: 4px; color: white;")
        self.btn_cancel.clicked.connect(self.reject)

        self.btn_import = QPushButton("📂 Importuj CSV")
        self.btn_import.setStyleSheet("height: 35px; background-color: #2980b9; border: 1px solid #bdc3c7; border-radius: 4px; color: white; font-weight: bold;")
        self.btn_import.clicked.connect(self.import_csv_file)

        self.btn_save = QPushButton("Zapisz wpis")
        self.btn_save.setStyleSheet("font-weight: bold; height: 35px; background-color: #49BC5F; color: white;")
        self.btn_save.clicked.connect(self.accept)

        button_layout.addWidget(self.btn_cancel, 1)
        button_layout.addWidget(self.btn_import, 1)
        button_layout.addWidget(self.btn_save, 2)

        layout.addRow(button_layout)

    def import_csv_file(self):
        """Otwiera okno wyboru pliku CSV i wypełnia pola w oknie dialogowym"""
        # Pobieramy instancję bazy z rodzica (lub rodzica rodzica), aby odczytać ustawienie Syncthing
        db = getattr(self.parent(), 'db', None)
        initial_dir = ""
        
        if db and hasattr(db, 'get_setting'):
            syncthing_folder = db.get_setting('syncthing_folder', '')
            if syncthing_folder and syncthing_folder != 'Brak wybranego folderu' and os.path.exists(syncthing_folder):
                initial_dir = syncthing_folder

        # Jeśli brak folderu Syncthing, ustawiamy katalog domowy użytkownika
        if not initial_dir:
            initial_dir = os.path.expanduser("~")

        file_path, _ = QFileDialog.getOpenFileName(
            self, "Wybierz plik CSV wpisu", initial_dir, "Pliki CSV (*.csv);;Wszystkie pliki (*)"
        )
        
        if not file_path:
            return

        try:
            with open(file_path, mode='r', encoding='utf-8-sig') as file:
                reader = csv.reader(file, delimiter=';')
                header = next(reader, None)  # Pomijamy nagłówek
                row = next(reader, None)     # Pobieramy pierwszy wiersz danych

                if not row or len(row) < 5:
                    QMessageBox.warning(self, "Błąd", "Wybrany plik CSV jest pusty lub ma nieprawidłowy format.")
                    return

                # 1. Data
                qdate = QDate.fromString(row[0], "yyyy-MM-dd")
                if qdate.isValid():
                    self.date_input.setDate(qdate)

                # 2. Adres / Nazwa
                self.adres_input.setText(row[1])

                # 3. Przychód
                try:
                    przychod = float(row[2].replace(',', '.').replace(' zł', '').strip() or 0.0)
                except ValueError:
                    przychod = 0.0
                self.przychod_input.setValue(przychod)

                # 4. Koszt
                try:
                    koszt = float(row[3].replace(',', '.').replace(' zł', '').strip() or 0.0)
                except ValueError:
                    koszt = 0.0
                self.koszt_input.setValue(koszt)

                # 5. Opis (HTML z kolorami)
                self.opis_input.setHtml(row[4])

                # Zapamiętujemy ścieżkę, aby usunąć plik po zatwierdzeniu
                self.imported_file_path = file_path
                QMessageBox.information(self, "Sukces", "Dane z pliku CSV zostały wczytane do formularza!")

        except Exception as e:
            QMessageBox.critical(self, "Błąd", f"Nie udało się odczytać pliku CSV:\n{str(e)}")

    def accept(self):
        """Nadpisana metoda accept - po zapisaniu wpisu kasuje zaimportowany plik z dysku"""
        if self.imported_file_path:
            try:
                if os.path.exists(self.imported_file_path):
                    os.remove(self.imported_file_path)
            except Exception as e:
                print(f"Nie udało się usunąć pliku CSV z dysku: {e}")
        
        super().accept()

    def apply_preset(self, fg_color, bg_color):
        """Aplikuje kolory z presetu"""
        cursor = self.opis_input.textCursor()

        fmt = QTextCharFormat()
        fmt.setForeground(QColor(fg_color))
        fmt.setBackground(QColor(bg_color))

        if cursor.hasSelection():
            cursor.mergeCharFormat(fmt)
            self.opis_input.setTextCursor(cursor)
        else:
            self.opis_input.setCurrentCharFormat(fmt)

        self.opis_input.setFocus()
        self.update_format_buttons()

    def create_tool_btn(self, text, tooltip, callback, bold=False, italic=False, underline=False):
        btn = QPushButton(text)
        btn.setCheckable(True)
        btn.setFixedSize(48, 28)
        btn.setToolTip(tooltip)
        btn.setStyleSheet("""
            QPushButton { background-color: #e3f8fa; color: black; border: 1px solid #2980b9; border-radius: 4px; font-weight: bold; }
            QPushButton:hover { background-color: #2980b9; }
            QPushButton:checked { background-color: #2ecc71; border: 1px solid #27ae60; }
        """)
        font = btn.font()
        font.setBold(bold)
        font.setItalic(italic)
        font.setUnderline(underline)
        btn.setFont(font)
        btn.clicked.connect(callback)
        return btn

    def update_color_icon(self, button, color, is_bg):
        real_color = QColor(color)
        pixmap = QPixmap(24, 24)
        pixmap.fill(Qt.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.Antialiasing)

        if is_bg:
            painter.setBrush(QBrush(real_color))
            painter.setPen(QColor("#bdc3c7"))
            painter.drawRoundedRect(2, 4, 25, 16, 3, 3)
            text_color = Qt.white if real_color.lightness() < 128 else Qt.black
            painter.setPen(text_color)
            font = painter.font()
            font.setBold(True)
            font.setPointSize(13)
            painter.setFont(font)
            painter.drawText(pixmap.rect(), Qt.AlignCenter, "ab")
        else:
            painter.setPen(Qt.black)
            font = painter.font()
            font.setBold(True)
            font.setPointSize(13)
            painter.setFont(font)
            painter.drawText(0, 0, 24, 18, Qt.AlignCenter, "A")
            painter.setBrush(QBrush(real_color))
            painter.setPen(Qt.NoPen)
            painter.drawRect(4, 18, 16, 4)

        painter.end()
        button.setIcon(QIcon(pixmap))

    def update_format_buttons(self):
        fmt = self.opis_input.currentCharFormat()

        self.btn_bold.blockSignals(True)
        self.btn_italic.blockSignals(True)
        self.btn_under.blockSignals(True)
        self.size_combo.blockSignals(True)

        self.btn_bold.setChecked(fmt.fontWeight() == QFont.Bold)
        self.btn_italic.setChecked(fmt.fontItalic())
        self.btn_under.setChecked(fmt.fontUnderline())

        point_size = fmt.fontPointSize()
        curr_size = str(int(point_size)) if point_size > 0 else "10"
        self.size_combo.setCurrentText(curr_size)

        fg_brush = fmt.foreground()
        text_col = fg_brush.color() if fg_brush.style() != Qt.NoBrush else QColor(Qt.black)

        bg_brush = fmt.background()
        bg_col = bg_brush.color() if bg_brush.style() != Qt.NoBrush else QColor(Qt.white)

        self.update_color_icon(self.btn_text_color, text_col, is_bg=False)
        self.update_color_icon(self.btn_bg_color, bg_col, is_bg=True)

        self.btn_bold.blockSignals(False)
        self.btn_italic.blockSignals(False)
        self.btn_under.blockSignals(False)
        self.size_combo.blockSignals(False)

    def toggle_bold(self):
        fmt = self.opis_input.currentCharFormat()
        fmt.setFontWeight(QFont.Bold if self.btn_bold.isChecked() else QFont.Normal)
        self.opis_input.mergeCurrentCharFormat(fmt)

    def toggle_italic(self):
        fmt = self.opis_input.currentCharFormat()
        fmt.setFontItalic(self.btn_italic.isChecked())
        self.opis_input.mergeCurrentCharFormat(fmt)

    def toggle_underline(self):
        fmt = self.opis_input.currentCharFormat()
        fmt.setFontUnderline(self.btn_under.isChecked())
        self.opis_input.mergeCurrentCharFormat(fmt)

    def change_font_size(self, size_str):
        fmt = self.opis_input.currentCharFormat()
        fmt.setFontPointSize(float(size_str))
        self.opis_input.mergeCurrentCharFormat(fmt)

    def choose_color(self, for_background):
        color = QColorDialog.getColor()
        if color.isValid():
            fmt = self.opis_input.currentCharFormat()
            if for_background:
                fmt.setBackground(color)
            else:
                fmt.setForeground(color)
            self.opis_input.mergeCurrentCharFormat(fmt)
            self.update_format_buttons()

    def clear_formatting(self):
        self.opis_input.setCurrentCharFormat(QTextCharFormat())
        self.update_format_buttons()

    def get_data(self):
        return {
            "data": self.date_input.date().toString("yyyy-MM-dd"),
            "adres": self.adres_input.text(),
            "przychod": self.przychod_input.value(),
            "koszt": self.koszt_input.value(),
            "opis": self.opis_input.toHtml()
        }
