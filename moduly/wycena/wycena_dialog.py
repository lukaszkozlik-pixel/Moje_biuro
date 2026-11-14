from PySide6.QtWidgets import (QDialog, QFormLayout, QLineEdit, QDoubleSpinBox,
                               QPushButton, QVBoxLayout, QHBoxLayout, QGroupBox, QComboBox)
from PySide6.QtCore import Qt, QDate
from style import MODULE_STYLE

class WycenaDialog(QDialog):
    def __init__(self, parent=None, db_manager=None):
        super().__init__(parent)
        self.db = db_manager
        self.setWindowTitle("Szczegóły pozycji")
        self.setStyleSheet(MODULE_STYLE)
        self.setMinimumWidth(550)

        main_layout = QVBoxLayout(self)
        main_layout.setSpacing(15)

        # --- SEKCJA 1: Podstawowe informacje ---
        group_info = QGroupBox("Podstawowe informacje")
        layout_info = QFormLayout(group_info)

        # 👇 LISTA ROZWIJANA Z REMANENTU
        self.combo_produkty = QComboBox()
        self.combo_produkty.addItem("-- Wybierz towar z remanentu (opcjonalnie) --", None)
        
        if self.db:
            current_year = QDate.currentDate().year()
            items = self.db.get_inventory_items(current_year)
            if not items:
                items = self.db.get_inventory_items(current_year - 1)
            
            for item in items:
                # item[4] = nazwa, item[6] = cena zakupu
                name = item[4]
                price = item[6]
                self.combo_produkty.addItem(f"{name} ({price:.2f} zł)", item)

        self.combo_produkty.currentIndexChanged.connect(self.on_product_selected)

        self.edit_nazwa = QLineEdit()
        self.edit_nazwa.setPlaceholderText("Wpisz nazwę towaru / usługi...")

        self.edit_uwagi = QLineEdit()
        self.edit_uwagi.setPlaceholderText("Dodatkowe informacje, opcje...")

        layout_info.addRow("Z remanentu:", self.combo_produkty)
        layout_info.addRow("Nazwa:", self.edit_nazwa)
        layout_info.addRow("Uwagi:", self.edit_uwagi)
        main_layout.addWidget(group_info)

        # --- SEKCJA 2: Kalkulacja i Finanse ---
        group_calc = QGroupBox("Kalkulacja finansowa")
        layout_calc = QFormLayout(group_calc)

        self.edit_zakup = self._create_spinbox(1000000, 2)
        self.edit_marza = self._create_spinbox(10000, 1, suffix=" %", min_val=-99)
        self.edit_cena_j = self._create_spinbox(1000000, 2, suffix=" zł")
        self.edit_ilosc = self._create_spinbox(1000000, 2)

        self.edit_wartosc = self._create_spinbox(1000000, 2, suffix=" zł")
        self.edit_wartosc.setReadOnly(True)
        self.edit_wartosc.setStyleSheet("background-color: #f0f0f0; font-weight: bold; color: #2c3e50;")
        self.edit_wartosc.setButtonSymbols(QDoubleSpinBox.NoButtons)

        layout_calc.addRow("Cena zakupu netto:", self.edit_zakup)
        layout_calc.addRow("Narzut/Marża:", self.edit_marza)
        layout_calc.addRow("Cena jedn. (sprzedaż):", self.edit_cena_j)
        layout_calc.addRow("Ilość:", self.edit_ilosc)
        layout_calc.addRow("WARTOŚĆ CAŁKOWITA:", self.edit_wartosc)
        main_layout.addWidget(group_calc)

        # --- Podłączenie sygnałów ---
        self.edit_zakup.valueChanged.connect(self.recalc_price)
        self.edit_marza.valueChanged.connect(self.recalc_price)
        self.edit_cena_j.valueChanged.connect(self.recalc_margin_and_total)
        self.edit_ilosc.valueChanged.connect(self.recalc_total)

        # --- SEKCJA 3: Przyciski akcji ---
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        self.btn_cancel = QPushButton("Anuluj")
        self.btn_cancel.clicked.connect(self.reject)

        self.btn_ok = QPushButton("Zatwierdź pozycję")
        self.btn_ok.setMinimumWidth(150)
        self.btn_ok.setStyleSheet("font-weight: bold; background-color: #2980b9; color: white;")
        self.btn_ok.clicked.connect(self.accept)

        btn_layout.addWidget(self.btn_cancel)
        btn_layout.addWidget(self.btn_ok)
        main_layout.addLayout(btn_layout)

    def on_product_selected(self, index):
        """Automatycznie uzupełnia nazwę i cenę zakupu po wybraniu towaru z listy"""
        item_data = self.combo_produkty.currentData()
        if item_data:
            # item_data to krotka z bazy: indeks 4 to nazwa, indeks 6 to cena zakupu
            name = item_data[4]
            price = item_data[6]
            self.edit_nazwa.setText(str(name or ""))
            self.edit_zakup.setValue(self.safe_float(price))

    def _create_spinbox(self, max_val, decimals, suffix="", min_val=0):
        sb = QDoubleSpinBox()
        sb.setRange(min_val, max_val)
        sb.setDecimals(decimals)
        sb.setSuffix(suffix)
        sb.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        return sb

    def recalc_price(self):
        self.edit_cena_j.blockSignals(True)
        self.edit_cena_j.setValue(self.edit_zakup.value() * (1 + self.edit_marza.value()/100))
        self.edit_cena_j.blockSignals(False)
        self.recalc_total()

    def recalc_margin_and_total(self):
        self.edit_marza.blockSignals(True)
        z = self.edit_zakup.value()
        if z > 0: self.edit_marza.setValue(((self.edit_cena_j.value()/z)-1)*100)
        self.edit_marza.blockSignals(False)
        self.recalc_total()

    def recalc_total(self):
        self.edit_wartosc.setValue(self.edit_cena_j.value() * self.edit_ilosc.value())

    def get_data(self):
        return {"nazwa": self.edit_nazwa.text(),
                "zakup": self.edit_zakup.value(),
                "marza": self.edit_marza.value(),
                "cena_j": self.edit_cena_j.value(),
                "ilosc": self.edit_ilosc.value(),
                "wartosc": self.edit_wartosc.value(),
                "uwagi": self.edit_uwagi.text()
                }

    def fill_data(self, d):
        self.edit_nazwa.setText(str(d[3] or ""))
        self.edit_zakup.setValue(self.safe_float(d[4]))
        self.edit_marza.setValue(self.safe_float(d[5]))
        self.edit_cena_j.setValue(self.safe_float(d[6]))
        self.edit_ilosc.setValue(self.safe_float(d[7]))
        self.edit_wartosc.setValue(self.safe_float(d[8]))
        self.edit_uwagi.setText(str(d[9] or ""))

    def safe_float(self, value, default=0.0):
        if value is None:
            return default
        try:
            return float(value)
        except (ValueError, TypeError):
            return default
