from PySide6.QtWidgets import (QDialog, QLineEdit, QPushButton, QLabel,
                             QFormLayout, QDoubleSpinBox, QComboBox, QFileDialog, QHBoxLayout)
from PySide6.QtGui import QPixmap
from PySide6.QtCore import Qt
import os

class RemanentEntryDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Szczegóły towaru")
        self.setMinimumWidth(500)
        self.image_path = "" # Przechowuje ścieżkę do zdjęcia
        self.setup_ui()

        self.edit_cena.valueChanged.connect(self.calculate)
        self.edit_ilosc.valueChanged.connect(self.calculate)
        self.edit_stan_fakt.valueChanged.connect(self.calculate)

    def setup_ui(self):
        layout = QFormLayout(self)
        self.edit_nazwa = QLineEdit()
        self.edit_jedn = QComboBox()
        self.edit_jedn.addItems(["szt.", "kg", "mb", "m2", "opk.", "litr"])
        self.edit_jedn.setEditable(True)

        self.edit_cena = QDoubleSpinBox()
        self.edit_cena.setRange(0, 999999); self.edit_cena.setDecimals(2); self.edit_cena.setSuffix(" zł")

        self.edit_ilosc = QDoubleSpinBox()
        self.edit_ilosc.setRange(0, 999999); self.edit_ilosc.setDecimals(3)

        self.edit_stan_fakt = QDoubleSpinBox()
        self.edit_stan_fakt.setRange(0, 999999); self.edit_stan_fakt.setDecimals(3)

        self.lbl_wartosc = QLabel("0.00 zł")
        self.lbl_roznica = QLabel("0.000")
        self.lbl_roznica.setStyleSheet("font-weight: bold; font-size: 14px;")
        
        # --- SEKCJA ZDJĘCIA ---
        img_layout = QHBoxLayout()
        self.btn_select_img = QPushButton("Wybierz zdjęcie...")
        self.btn_select_img.clicked.connect(self.select_image)
        self.btn_clear_img = QPushButton("Usuń zdjęcie")
        self.btn_clear_img.setStyleSheet("color: #c0392b;")
        self.btn_clear_img.clicked.connect(self.clear_image)
        
        self.lbl_img_preview = QLabel("Brak zdjęcia")
        self.lbl_img_preview.setFixedSize(50, 50)
        self.lbl_img_preview.setStyleSheet("border: 1px solid #bdc3c7; background: #ecf0f1;")
        self.lbl_img_preview.setAlignment(Qt.AlignCenter)

        img_layout.addWidget(self.btn_select_img)
        img_layout.addWidget(self.btn_clear_img)
        img_layout.addWidget(self.lbl_img_preview)

        layout.addRow("Zdjęcie:", img_layout)
        layout.addRow("Nazwa:", self.edit_nazwa)
        layout.addRow("J.m.:", self.edit_jedn)
        layout.addRow("Cena brutto:", self.edit_cena)
        layout.addRow("Ilość:", self.edit_ilosc)
        layout.addRow("Wartość razem:", self.lbl_wartosc)
        layout.addRow("Stan rzeczywisty:", self.edit_stan_fakt)
        layout.addRow("Nadwyżka/Brak:", self.lbl_roznica)

        self.btn_save = QPushButton("Zapisz")
        self.btn_save.clicked.connect(self.accept)
        layout.addRow(self.btn_save)
        
    def select_image(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "Wybierz zdjęcie towaru", "", "Obrazy (*.png *.jpg *.jpeg *.bmp)")
        if file_path:
            self.image_path = file_path
            self.update_preview()

    def clear_image(self):
        self.image_path = ""
        self.update_preview()

    def update_preview(self):
        if self.image_path and os.path.exists(self.image_path):
            pixmap = QPixmap(self.image_path).scaled(50, 50, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            self.lbl_img_preview.setPixmap(pixmap)
        else:
            self.lbl_img_preview.clear()
            self.lbl_img_preview.setText("Brak")

    def calculate(self):
        c, i, s = self.edit_cena.value(), self.edit_ilosc.value(), self.edit_stan_fakt.value()
        w, r = c * i, s - i
        self.lbl_wartosc.setText(f"{w:.2f} zł")
        self.lbl_roznica.setText(f"{r:+.3f}")
        color = "#27ae60" if r > 0 else "#e74c3c" if r < 0 else "black"
        self.lbl_roznica.setStyleSheet(f"font-weight: bold; color: {color};")

    def fill_data(self, d):
        self.edit_nazwa.setText(d['nazwa'])
        self.edit_jedn.setCurrentText(d['jedn'])
        self.edit_cena.setValue(d['cena'])
        self.edit_ilosc.setValue(d['ilosc'])
        self.edit_stan_fakt.setValue(d['stan_fakt'])
        self.image_path = d.get('image_path', '')
        self.update_preview()
        self.calculate()

    def get_data(self):
        c, i, s = self.edit_cena.value(), self.edit_ilosc.value(), self.edit_stan_fakt.value()
        return {
            "nazwa": self.edit_nazwa.text(),
            "jedn": self.edit_jedn.currentText(),
            "cena": c,
            "ilosc": i,
            "wartosc": c*i,
            "stan_fakt": s,
            "roznica": s-i,
            "image_path": self.image_path
        }
