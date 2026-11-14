import os
from PySide6.QtWidgets import QFileDialog, QMessageBox
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

def generuj_wycena_pdf(parent, dane_wyceny, adres_klienta):
    path, _ = QFileDialog.getSaveFileName(parent, "Zapisz", "Oferta.pdf", "PDF (*.pdf)")
    if not path:
        return

    font_path = os.path.join(os.path.dirname(__file__), "arial.ttf")
    if os.path.exists(font_path):
        pdfmetrics.registerFont(TTFont('ArialPl', font_path))
        main_font = 'ArialPl'
    else:
        main_font = 'Helvetica'

    doc = SimpleDocTemplate(path, pagesize=A4, topMargin=1.5*cm, bottomMargin=1.5*cm)
    elements = []


    style_tytul = ParagraphStyle('Tyt', fontName=main_font, fontSize=18, alignment=1, spaceAfter=20)
    style_label = ParagraphStyle('Lab', fontName=main_font, fontSize=10, leading=12)
    style_adres = ParagraphStyle('Adr', fontName=main_font, fontSize=11, leading=14, spaceAfter=15)

    elements.append(Paragraph("OFERTA HANDLOWA", style_tytul))
    elements.append(Paragraph("ZAMAWIAJĄCY / ADRESAT:", style_label))
    elements.append(Paragraph(adres_klienta.replace("\n", "<br/>") if adres_klienta else "...", style_adres))
    elements.append(Spacer(1, 0.5*cm))

    t_data = [["Lp", "Nazwa towaru / usługi", "Cena J.", "Ilość", "Wartość"]]
    suma_total = 0
    for i, item in enumerate(dane_wyceny, 1):
        t_data.append([str(i), item['n'], f"{item['c']:.2f}", f"{item['i']:.2f}", f"{item['w']:.2f}"])
        suma_total += item['w']

    t_data.append(["", "", "", "SUMA:", f"{suma_total:.2f} zł", ""])

    table = Table(t_data, colWidths=[1*cm, 7.5*cm, 2.5*cm, 2*cm, 2.5*cm])
    table.setStyle(TableStyle([
        ('FONTNAME', (0,0), (-1,-1), main_font),
        ('GRID', (0,0), (-1,-2), 0.5, colors.black),
        ('BACKGROUND', (0,0), (-1,0), colors.lightgrey),
        ('ALIGN', (2,1), (4,-1), 'RIGHT'),
        ('LINEABOVE', (3,-1), (4,-1), 1, colors.black),
        ('FONTSIZE', (3,-1), (4,-1), 11),
    ]))

    elements.append(table)
    try:
        doc.build(elements)
        QMessageBox.information(parent, "Sukces", "PDF wygenerowany.")
    except Exception as e:
        QMessageBox.critical(parent, "Błąd", str(e))
