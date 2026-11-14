from PySide6.QtWidgets import QCalendarWidget
from PySide6.QtCore import Qt
from PySide6.QtGui import QPainter, QColor, QBrush


# =======================================================
# JEDNO ŹRÓDŁO PRAWDY dla kolorów zdarzeń
# Kalendarz (kropki, tła) i tabela (tekst, tła wierszy)
# korzystają z tej samej palety.
# =======================================================
EVENT_COLORS = {
    # typy z mobilnego kalendarza (PWA)
    "sluzbowy":  {"fg": QColor("#d35400"), "bg": QColor(253, 235, 208, 90), "icon": "🟠",
                  "dot": QColor("#e67e22"), "allday_bg": QColor(250, 179, 135, 170)},
    "prywatny":  {"fg": QColor("#2980b9"), "bg": QColor(212, 234, 249, 90), "icon": "🔵",
                  "dot": QColor("#2980b9"), "allday_bg": QColor(133, 193, 233, 170)},
    # typy z dziennika
    "przychod":  {"fg": QColor("#2ec4b6"), "bg": QColor(46, 196, 182, 60),  "icon": "🟢",
                  "dot": QColor("#2ec4b6"), "allday_bg": QColor(46, 196, 182, 170)},
    "koszt":     {"fg": QColor("#e71d36"), "bg": QColor(231, 29, 54, 60),   "icon": "🔴",
                  "dot": QColor("#e71d36"), "allday_bg": QColor(231, 29, 54, 170)},
    "zus":       {"fg": QColor("#9b59b6"), "bg": QColor(155, 89, 182, 60),  "icon": "🟣",
                  "dot": QColor("#9b59b6"), "allday_bg": QColor(155, 89, 182, 170)},
    "inne":      {"fg": QColor("#3498db"), "bg": QColor(52, 152, 219, 60),  "icon": "🔵",
                  "dot": QColor("#3498db"), "allday_bg": QColor(52, 152, 219, 170)},
}


def get_event_style(typ):
    """Zwraca styl zdarzenia: {'fg', 'bg', 'icon', 'dot'} — używane wszędzie."""
    return EVENT_COLORS.get(typ, EVENT_COLORS["inne"])


class EventCalendarWidget(QCalendarWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.events_by_date = {}      # Kropki: {'YYYY-MM-DD': {'przychod', 'koszt', ...}}
        self.allday_by_date = {}      # Tła całodniowe: {'YYYY-MM-DD': {'sluzbowy', 'prywatny'}}

    def set_events_by_date(self, events_dict):
        """Ustawia dane dla kropek (zdarzenia godzinowe)."""
        self.events_by_date = events_dict
        self.update()

    def set_allday_by_date(self, allday_dict):
        """Ustawia dane dla teł całodniowych: {'YYYY-MM-DD': {'sluzbowy', 'prywatny'}}."""
        self.allday_by_date = allday_dict
        self.update()

    def paintCell(self, painter, rect, date):
        date_str = date.toString("yyyy-MM-dd")

        painter.save()
        painter.setRenderHint(QPainter.Antialiasing)

        # 1. Standardowe rysowanie dnia przez Qt — NAJPIERW
        super().paintCell(painter, rect, date)

        # 2. Nakładka tła całodniowego (po tle Qt!)
        if date_str in self.allday_by_date:
            allday_types = self.allday_by_date[date_str]
            has_sluzbowy = "sluzbowy" in allday_types
            has_prywatny = "prywatny" in allday_types

            if has_sluzbowy and has_prywatny:
                half_width = rect.width() / 2
                painter.fillRect(rect.x(), rect.y(), half_width, rect.height(),
                                 QBrush(get_event_style("sluzbowy")["allday_bg"]))
                painter.fillRect(rect.x() + half_width, rect.y(), half_width, rect.height(),
                                 QBrush(get_event_style("prywatny")["allday_bg"]))
            elif has_sluzbowy:
                painter.fillRect(rect, QBrush(get_event_style("sluzbowy")["allday_bg"]))
            elif has_prywatny:
                painter.fillRect(rect, QBrush(get_event_style("prywatny")["allday_bg"]))

        # 3. Kropki (zdarzenia godzinowe)
        if date_str in self.events_by_date:
            types_set = self.events_by_date[date_str]
            if types_set:
                painter.setPen(Qt.NoPen)

                priority_order = ["sluzbowy", "prywatny", "przychod", "koszt", "zus", "inne"]
                active_types = [t for t in priority_order if t in types_set]

                dot_radius = 2.5
                spacing = 3
                count = len(active_types)

                total_width = count * (dot_radius * 2) + (count - 1) * spacing
                start_x = rect.center().x() - (total_width / 2) + dot_radius
                center_y = rect.bottom() - 5

                for i, etype in enumerate(active_types):
                    painter.setBrush(get_event_style(etype)["dot"])

                    x = start_x + i * (dot_radius * 2 + spacing)
                    painter.drawEllipse(
                        x - dot_radius,
                        center_y - dot_radius,
                        dot_radius * 2,
                        dot_radius * 2
                    )

        painter.restore()
