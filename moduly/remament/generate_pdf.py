import os
from PySide6.QtWidgets import QFileDialog, QMessageBox, QDialog, QVBoxLayout, QDateEdit, QLabel, QPushButton
from PySide6.QtCore import QDate

from reportlab.lib.pagesizes import A4, landscape
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

# --- FUNKCJA POMOCNICZA DLA NUMERACJI STRON ---
def add_page_number(canvas, doc):
    canvas.saveState()
    canvas.setFont('ArialPl', 9)
    page_number_text = f"Strona {doc.page} z %d"
    # Numeracja zostanie uzupełniona na końcu przez ReportLab
    canvas.drawRightString(28.7*cm, 0.75*cm, page_number_text % doc.multi_page_count if hasattr(doc, 'multi_page_count') else f"Strona {doc.page}")
    canvas.restoreState()

# --- OKNO WYBORU DATY ---
class DateDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Data spisu")
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Wybierz datę sporządzenia spisu:"))
        self.date_edit = QDateEdit(QDate.currentDate())
        self.date_edit.setCalendarPopup(True)
        layout.addWidget(self.date_edit)
        btn = QPushButton("Zatwierdź")
        btn.clicked.connect(self.accept)
        layout.addWidget(btn)

def generuj_remanent_pdf(parent, rok, dane_z_bazy):
    # 1. WYBÓR DATY
    date_dlg = DateDialog(parent)
    if not date_dlg.exec():
        return
    wybrana_data = date_dlg.date_edit.date().toString("dd.MM.yyyy")

    # 2. WYBÓR ŚCIEŻKI
    domyslna_nazwa = f"Remanent_{rok}.pdf"
    path, _ = QFileDialog.getSaveFileName(parent, "Zapisz PDF", domyslna_nazwa, "PDF (*.pdf)")
    if not path: return

    # 3. CZCIONKA ARIAL
    font_path = os.path.join(os.path.dirname(__file__), "arial.ttf")
    if os.path.exists(font_path):
        pdfmetrics.registerFont(TTFont('ArialPl', font_path))
        main_font = 'ArialPl'
    else:
        main_font = 'Helvetica'

    # 4. KONFIGURACJA DOKUMENTU
    doc = SimpleDocTemplate(
        path,
        pagesize=landscape(A4),
        topMargin=1*cm,
        bottomMargin=1.5*cm,
        leftMargin=1*cm,
        rightMargin=1*cm
    )

    elements = []
    #styles = getSampleStyleSheet()
    styl_tytul = ParagraphStyle('Tyt', fontName=main_font, fontSize=14, alignment=1, spaceAfter=10)

    elements.append(Paragraph(f"SPIS Z NATURY ZA ROK {rok}", styl_tytul))
    elements.append(Paragraph(f"sporządzony na dzień {wybrana_data} r.", styl_tytul))
    elements.append(Spacer(1, 0.5*cm))

    # 5. TABELA
    data = [
        ["Lp", "Rodzaj materiału lub towaru handlowego", "J.m.", "Ilość", "Cena jednostkowa\nw zł i gr", "Wartość razem\n(kol. 4 x 5)"],

    ]

    total_val = 0.0
    ostatni_nr = 0

    for i, row in enumerate(dane_z_bazy, 1):
        try:
            # Poprawione indeksy zgodnie z aktualną strukturą bazy:
            nazwa = str(row[4] or '')          # name
            jm = str(row[5] or '')             # unit
            cena = float(row[6] or 0.0)        # purchase_price
            ilosc = float(row[7] or 0.0)       # quantity
            
            wartosc = cena * ilosc
            data.append([str(i), nazwa, jm, f"{ilosc:.3f}", f"{cena:.2f}", f"{wartosc:.2f}"])
            total_val += wartosc
            ostatni_nr = i
        except (ValueError, TypeError) as e:
            print(f"Pominięto wiersz nr {i} z powodu błędu danych: {e}")
            continue

    # WIERSZ ZAKOŃCZENIA SPISU
    data.append(["", f"Spis zakończono na pozycji: {ostatni_nr}", "", "", "SUMA:", f"{total_val:.2f} zł"])

    table = Table(data, colWidths=[1*cm, 12*cm, 2*cm, 3*cm, 4*cm, 4*cm], repeatRows=2)
    table.setStyle(TableStyle([
        ('FONTNAME', (0,0), (-1,-1), main_font),
        ('FONTSIZE', (0,0), (-1,-1), 9),
        ('GRID', (0,0), (-1,-2), 0.5, colors.black),
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('ALIGN', (1,2), (1,-2), 'LEFT'),
        ('BACKGROUND', (0,0), (-1,1), colors.lightgrey),
        ('ALIGN', (1,-1), (1,-1), 'LEFT'), # Napis "Spis zakończono" do lewej
        ('ALIGN', (5,-1), (5,-1), 'RIGHT'), # Suma do prawej
        ('SPAN', (1,-1), (3,-1)), # Łączymy komórki dla napisu zakończenia
    ]))

    elements.append(table)
    elements.append(Spacer(1, 1.5*cm))

    # PODPISY
    p_data = [
        ["........................................", "........................................"],
        ["podpis osoby sporządzającej", "podpis właściciela / komisji"]
    ]
    tp = Table(p_data, colWidths=[13*cm, 13*cm])
    tp.setStyle(TableStyle([('FONTNAME', (0,0), (-1,-1), main_font), ('ALIGN', (0,0), (-1,-1), 'CENTER'), ('FONTSIZE', (0,0), (-1,-1), 9)]))
    elements.append(tp)

    # 6. GENEROWANIE Z NUMERACJĄ STRON
    try:
        # Przekazujemy funkcję add_page_number do doc.build
        doc.build(elements, onFirstPage=add_page_number, onLaterPages=add_page_number)
        QMessageBox.information(parent, "Sukces", "PDF wygenerowany pomyślnie.")
    except Exception as e:
        QMessageBox.critical(parent, "Błąd PDF", f"Szczegóły: {e}")
