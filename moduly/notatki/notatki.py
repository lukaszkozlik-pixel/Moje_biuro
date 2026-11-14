import os
import json
import shutil
import re
from datetime import datetime
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication, QLabel, QLineEdit, QPushButton, QTextEdit, QVBoxLayout, QHBoxLayout,
    QTableWidget, QTableWidgetItem, QWidget, QMessageBox, QAbstractItemView, QHeaderView,
    QSplitter, QColorDialog, QFileDialog, QCheckBox
)
from PySide6.QtGui import QTextListFormat, QTextDocument, QFont, QColor
from app_config import get_db_path


def get_plik_notatek_path():
    """Wyznacza ścieżkę pliku JSON w tym samym folderze, w którym znajduje się baza danych."""
    try:
        db_path = get_db_path()
        db_dir = os.path.dirname(os.path.abspath(db_path))
        return os.path.join(db_dir, "notatki_desktop.json")
    except Exception:
        return os.path.join("dane", "notatki_desktop.json")


# --- ZARZĄDZANIE DANYMI ---
class MenedzerNotatek:
    def __init__(self):
        self.plik_notatek = get_plik_notatek_path()
        self.notatki = self.wczytaj_dane()

    def wczytaj_dane(self):
        self.plik_notatek = get_plik_notatek_path()  # Odświeżamy ścieżkę przy każdym odczycie
        if not os.path.exists(self.plik_notatek):
            return []
        try:
            with open(self.plik_notatek, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            print(f"Błąd odczytu pliku notatek ({self.plik_notatek}): {e}")
            return []

    def zapisz_dane(self):
        try:
            os.makedirs(os.path.dirname(self.plik_notatek), exist_ok=True)
            with open(self.plik_notatek, "w", encoding="utf-8") as f:
                json.dump(self.notatki, f, ensure_ascii=False, indent=4)
        except Exception as e:
            print(f"Błąd zapisu pliku notatek ({self.plik_notatek}): {e}")

    def dodaj_notatke(self, tekst, pilne=False):
        nowa_notatka = {
            "id": str(datetime.now().timestamp()),
            "text": tekst,
            "created_at": datetime.now().isoformat(),
            "urgent": pilne
        }
        self.notatki.insert(0, nowa_notatka)
        self.zapisz_dane()

    def edytuj_notatke(self, id_notatki, nowy_tekst):
        for notatka in self.notatki:
            if notatka["id"] == id_notatki:
                notatka["text"] = nowy_tekst
                self.zapisz_dane()
                break

    def usun_notatke(self, id_notatki):
        self.notatki = [n for n in self.notatki if n["id"] != id_notatki]
        self.zapisz_dane()

    def wyczysc_wszystko(self):
        self.notatki = []
        self.zapisz_dane()


# --- GŁÓWNY WIDŻET APLIKACJI ---
class TodoWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.manager = MenedzerNotatek()
        self.all_tasks = []
        self.current_task_id = None

        self.setup_ui()
        self.refresh_ui()

    def setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(10)

        # --- GÓRNY PASEK ---
        top_bar = QHBoxLayout()

        self.btn_add = QPushButton("➕ Nowa Notatka")
        self.btn_add.setFixedHeight(36)
        self.btn_add.setCursor(Qt.PointingHandCursor)
        self.btn_add.setStyleSheet("""
            QPushButton { background-color: #2ecc71; color: white; font-weight: bold; border-radius: 5px; padding: 0 15px; font-size: 13px; }
            QPushButton:hover { background-color: #27ae60; }
        """)
        self.btn_add.clicked.connect(self.prepare_new_note)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("🔍 Szukaj w notatkach...")
        self.search_input.setClearButtonEnabled(True)
        self.search_input.setFixedHeight(36)
        self.search_input.setStyleSheet("border: 1px solid #dcdde1; border-radius: 4px; padding: 4px 10px; font-size: 13px; background-color: #ffffff; color: black;")
        self.search_input.textChanged.connect(self.filter_tasks)

        top_bar.addWidget(self.btn_add)
        top_bar.addWidget(self.search_input, 1)
        main_layout.addLayout(top_bar)

        splitter = QSplitter(Qt.Horizontal)

        # --- LEWY PANEL (TABELA) ---
        self.table = QTableWidget()
        self.table.setColumnCount(3)
        self.table.setHorizontalHeaderLabels(["Data", "Godz.", "Nagłówek / Skrót"])
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setDefaultSectionSize(35)

        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.Stretch)

        self.table.setStyleSheet("""
            QTableWidget { background-color: #ffffff; color: black; gridline-color: #dcdde1; font-size: 13px; }
            QHeaderView::section { background-color: #f1f2f6; color: black; padding: 5px; border: 1px solid #dcdde1; font-weight: bold; }
        """)
        self.table.itemSelectionChanged.connect(self.on_selection_changed)

        splitter.addWidget(self.table)

        # --- PRAWY PANEL (WBUDOWANY EDYTOR) ---
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(8)

        # Pasek narzędzi formatowania
        self.toolbar_widget = QWidget()
        toolbar = QHBoxLayout(self.toolbar_widget)
        toolbar.setContentsMargins(0, 0, 0, 0)
        toolbar.setSpacing(5)

        self.btn_bold = self.create_tool_btn("B", "Pogrubienie", self.toggle_bold, bold=True)
        self.btn_italic = self.create_tool_btn("I", "Kursywa", self.toggle_italic, italic=True)
        self.btn_ul = self.create_tool_btn("U", "Podkreślenie", self.toggle_underline, underline=True)

        wspolny_styl = """
            QPushButton { background-color: #e3f8fa; color: black; border: 1px solid #2980b9; border-radius: 4px; font-weight: bold; }
            QPushButton:hover { background-color: #2980b9; color: white; }
        """

        self.btn_list = QPushButton("• Lista")
        self.btn_list.setFixedHeight(28)
        self.btn_list.setStyleSheet(wspolny_styl + "QPushButton { padding: 0 10px; }")
        self.btn_list.clicked.connect(self.toggle_bullet_list)

        self.btn_color = QPushButton("Kolor")
        self.btn_color.setFixedHeight(28)
        self.btn_color.setStyleSheet(wspolny_styl + "QPushButton { color: #e74c3c; padding: 0 10px; } QPushButton:hover { color: white; }")
        self.btn_color.clicked.connect(self.change_text_color)

        toolbar.addWidget(self.btn_bold)
        toolbar.addWidget(self.btn_italic)
        toolbar.addWidget(self.btn_ul)
        toolbar.addWidget(self.btn_list)
        toolbar.addWidget(self.btn_color)
        toolbar.addStretch()

        right_layout.addWidget(self.toolbar_widget)

        # Edytor tekstu
        self.preview_edit = QTextEdit()
        self.preview_edit.setPlaceholderText("Wpisz treść notatki tutaj...")
        self.preview_edit.setStyleSheet("""
            QTextEdit { background-color: #ffffff; color: black; border: 2px solid #3498db; border-radius: 5px; padding: 10px; font-size: 14px; }
            QTextEdit:focus { border: 2px solid #2ecc71; }
            QTextEdit[readOnly="true"] { background-color: #fcfcfc; border: 1px solid #dcdde1; }
        """)

        # Przyciski akcji
        actions_row = QHBoxLayout()

        self.chk_urgent = QCheckBox("🔥 Pilne")
        self.chk_urgent.setStyleSheet("font-weight: bold; color: #e74c3c; margin-right: 10px;")

        self.btn_edit_mode = QPushButton("✏️ Edytuj")
        self.btn_edit_mode.setStyleSheet("background-color: #3498db; color: white; border-radius: 4px; font-weight: bold; padding: 8px;")
        self.btn_edit_mode.clicked.connect(lambda: self.set_edit_mode(True))

        self.btn_save_note = QPushButton("💾 Zapisz zmiany")
        self.btn_save_note.setStyleSheet("background-color: #2ecc71; color: white; border-radius: 4px; font-weight: bold; padding: 8px;")
        self.btn_save_note.clicked.connect(self.save_current_note)

        self.btn_dont_save_note = QPushButton("❌ Anuluj")
        self.btn_dont_save_note.setStyleSheet("background-color: #FDECF0; color: black; border-radius: 4px; font-weight: bold; padding: 8px;")
        self.btn_dont_save_note.clicked.connect(self.dont_save_current_note)

        self.btn_del = QPushButton("🗑️ Usuń")
        self.btn_del.setStyleSheet("background-color: #e74c3c; color: white; border-radius: 4px; font-weight: bold; padding: 8px;")
        self.btn_del.clicked.connect(self.remove_selected_task)

        actions_row.addWidget(self.chk_urgent)
        actions_row.addWidget(self.btn_edit_mode)
        actions_row.addWidget(self.btn_save_note, 1)
        actions_row.addWidget(self.btn_dont_save_note)
        actions_row.addWidget(self.btn_del)

        right_layout.addWidget(self.preview_edit, 1)
        right_layout.addLayout(actions_row)

        splitter.addWidget(right_panel)
        splitter.setSizes([350, 450])

        main_layout.addWidget(splitter, 1)

        # --- DOLNY PASEK ---
        bottom_bar = QHBoxLayout()

        self.btn_clear = QPushButton("Wyczyść wszystko")
        self.btn_clear.setStyleSheet("color: #FFFFFF; border: 1px solid #e74c3c; padding: 5px 10px; border-radius: 4px;")
        self.btn_clear.clicked.connect(self.clear_all)

        self.btn_export = QPushButton("💾 Zapisz na dysku (Eksport)")
        self.btn_export.setStyleSheet("background-color: #9b59b6; color: white; border: none; padding: 5px 15px; border-radius: 4px; font-weight: bold;")
        self.btn_export.clicked.connect(self.export_to_disk)

        bottom_bar.addWidget(self.btn_clear)
        bottom_bar.addWidget(self.btn_export)
        bottom_bar.addStretch()
        main_layout.addLayout(bottom_bar)

        self.set_edit_mode(False)

    def create_tool_btn(self, text, tooltip, callback, bold=False, italic=False, underline=False):
        btn = QPushButton(text)
        btn.setToolTip(tooltip)
        btn.setStyleSheet("""
            QPushButton { background-color: #e3f8fa; color: black; border: 1px solid #2980b9; border-radius: 4px; font-weight: bold; }
            QPushButton:hover { background-color: #2980b9; color: white; }
        """)
        font = btn.font()
        font.setBold(bold)
        font.setItalic(italic)
        font.setUnderline(underline)
        btn.setFont(font)
        btn.clicked.connect(callback)
        return btn

    def set_edit_mode(self, enabled):
        self.preview_edit.setReadOnly(not enabled)
        self.toolbar_widget.setVisible(enabled)
        self.btn_save_note.setVisible(enabled)
        self.btn_dont_save_note.setVisible(enabled)
        self.chk_urgent.setVisible(enabled)
        self.chk_urgent.setEnabled(enabled)

        has_task = self.current_task_id is not None
        self.btn_edit_mode.setVisible(not enabled and has_task)
        self.btn_del.setVisible(not enabled and has_task)

    def toggle_bold(self):
        fmt = self.preview_edit.currentCharFormat()
        fmt.setFontWeight(QFont.Bold if fmt.fontWeight() != QFont.Bold else QFont.Normal)
        self.preview_edit.mergeCurrentCharFormat(fmt)

    def toggle_italic(self):
        fmt = self.preview_edit.currentCharFormat()
        fmt.setFontItalic(not fmt.fontItalic())
        self.preview_edit.mergeCurrentCharFormat(fmt)

    def toggle_underline(self):
        fmt = self.preview_edit.currentCharFormat()
        fmt.setFontUnderline(not fmt.fontUnderline())
        self.preview_edit.mergeCurrentCharFormat(fmt)

    def toggle_bullet_list(self):
        cursor = self.preview_edit.textCursor()
        cursor.createList(QTextListFormat.ListDisc)

    def change_text_color(self):
        color = QColorDialog.getColor()
        if color.isValid():
            self.preview_edit.setTextColor(color)

    def refresh_ui(self, tasks_to_show=None):
        if tasks_to_show is None:
            self.manager.notatki = self.manager.wczytaj_dane()
            self.all_tasks = self.manager.notatki
            tasks_to_show = self.all_tasks

        selected_id = self.current_task_id

        self.table.blockSignals(True)
        self.table.setRowCount(0)

        row_to_select = 0
        for row_idx, t in enumerate(tasks_to_show):
            self.table.insertRow(row_idx)

            date_str = t['created_at'][:10]
            time_str = t['created_at'][11:16]

            doc = QTextDocument()
            doc.setHtml(t['text'])
            clean_text = doc.toPlainText().replace('\n', ' ').strip()

            is_urgent = t.get('urgent', False)
            if is_urgent:
                clean_text = f"🔥 {clean_text}"

            snippet = clean_text if len(clean_text) <= 60 else clean_text[:60] + "..."

            item_date = QTableWidgetItem(date_str)
            item_time = QTableWidgetItem(time_str)
            item_snippet = QTableWidgetItem(snippet)

            if is_urgent:
                bg_color = QColor("#fde8e8")
                item_date.setBackground(bg_color)
                item_time.setBackground(bg_color)
                item_snippet.setBackground(bg_color)

                font = item_snippet.font()
                font.setBold(True)
                item_snippet.setFont(font)

            item_date.setTextAlignment(Qt.AlignCenter)
            item_time.setTextAlignment(Qt.AlignCenter)
            item_date.setData(Qt.UserRole, t['id'])

            self.table.setItem(row_idx, 0, item_date)
            self.table.setItem(row_idx, 1, item_time)
            self.table.setItem(row_idx, 2, item_snippet)

            if t['id'] == selected_id:
                row_to_select = row_idx

        self.table.blockSignals(False)

        if tasks_to_show and selected_id is not None:
            self.table.selectRow(row_to_select)
        elif tasks_to_show:
            self.table.selectRow(0)
        else:
            self.preview_edit.clear()
            self.current_task_id = None
            self.set_edit_mode(False)

    def on_selection_changed(self):
        selected_rows = self.table.selectedIndexes()
        if not selected_rows:
            return

        row = selected_rows[0].row()
        item_date = self.table.item(row, 0)
        if item_date:
            task_id = item_date.data(Qt.UserRole)
            task = next((t for t in self.all_tasks if t['id'] == task_id), None)
            if task:
                self.current_task_id = task['id']
                self.preview_edit.setHtml(task['text'])
                self.chk_urgent.setChecked(task.get('urgent', False))

                self.set_edit_mode(False)
                self.btn_save_note.setText("💾 Zapisz zmiany")

    def prepare_new_note(self):
        self.table.clearSelection()
        self.current_task_id = None
        self.preview_edit.clear()

        self.set_edit_mode(True)
        self.preview_edit.setFocus()
        self.btn_save_note.setText("💾 Zapisz nową")

    def dont_save_current_note(self):
        self.search_input.clear()
        self.refresh_ui()
        self.set_edit_mode(False)

    def save_current_note(self):
        plain_text = self.preview_edit.toPlainText().strip()
        if not plain_text:
            return

        html_text = self.preview_edit.toHtml().strip()
        is_urgent = self.chk_urgent.isChecked()

        if self.current_task_id:
            for notatka in self.manager.notatki:
                if notatka["id"] == self.current_task_id:
                    notatka["text"] = html_text
                    notatka["urgent"] = is_urgent
                    self.manager.zapisz_dane()
                    break
        else:
            self.manager.dodaj_notatke(html_text, pilne=is_urgent)
            self.current_task_id = self.manager.notatki[0]['id']

        self.search_input.clear()
        self.refresh_ui()
        self.set_edit_mode(False)

    def remove_selected_task(self):
        if not self.current_task_id:
            return

        if QMessageBox.question(self, "Potwierdzenie", "Czy na pewno chcesz usunąć tę notatkę?") == QMessageBox.Yes:
            self.manager.usun_notatke(self.current_task_id)
            self.current_task_id = None
            self.refresh_ui()

    def filter_tasks(self, query):
        query = query.lower().strip()
        if not query:
            self.refresh_ui(self.all_tasks)
            return

        filtered = [t for t in self.all_tasks if query in t['text'].lower()]
        self.refresh_ui(filtered)

    def clear_all(self):
        if QMessageBox.question(self, "Potwierdzenie", "Czy na pewno chcesz usunąć WSZYSTKIE swoje notatki z dysku?") == QMessageBox.Yes:
            self.manager.wyczysc_wszystko()
            self.current_task_id = None
            self.refresh_ui()

    def export_to_disk(self):
        selected_rows = self.table.selectionModel().selectedRows()

        if not selected_rows:
            QMessageBox.warning(self, "Brak zaznaczenia", "Proszę zaznaczyć w tabeli przynajmniej jedną notatkę do eksportu (użyj Ctrl lub Shift, aby zaznaczyć więcej).")
            return

        folder_path = QFileDialog.getExistingDirectory(self, "Wybierz folder do zapisu zaznaczonych notatek")

        if folder_path:
            try:
                ile_zapisano = 0

                for model_index in selected_rows:
                    row = model_index.row()
                    item_date = self.table.item(row, 0)

                    if not item_date:
                        continue

                    task_id = item_date.data(Qt.UserRole)
                    notatka = next((t for t in self.all_tasks if t['id'] == task_id), None)
                    if not notatka:
                        continue

                    doc = QTextDocument()
                    doc.setHtml(notatka['text'])
                    clean_text = doc.toPlainText().strip()
                    tekst_md = doc.toMarkdown()

                    data_bezpieczna = notatka['created_at'][:16].replace("T", "_").replace(":", "-")
                    if clean_text:
                        bezpieczny_tytul = re.sub(r'[\\/*?:"<>|\n]', "", clean_text[:20]).strip()
                        file_name = f"{data_bezpieczna}_{bezpieczny_tytul}.md"
                    else:
                        file_name = f"{data_bezpieczna}_Pusta_notatka.md"

                    file_path = os.path.join(folder_path, file_name)

                    with open(file_path, "w", encoding="utf-8") as f:
                        f.write(tekst_md)

                    ile_zapisano += 1

                QMessageBox.information(
                    self,
                    "Sukces",
                    f"Pomyślnie wyeksportowano {ile_zapisano} zaznaczonych notatek do folderu:\n{folder_path}"
                )
            except Exception as e:
                QMessageBox.critical(self, "Błąd", f"Wystąpił błąd podczas eksportu:\n{e}")


# --- MENEDŻER ---
class TodoManager:
    def __init__(self, parent_window, base_dir=None):
        self.parent = parent_window
        self.todo_widget = None

    def get_widget(self):
        if self.todo_widget is None:
            self.todo_widget = TodoWidget(self.parent)
        return self.todo_widget

    def has_any_tasks(self):
        manager = MenedzerNotatek()
        return len(manager.notatki) > 0
