# STYLIZACJA INTERFEJSU
MODULE_STYLE = """
    QWidget {
        font-size: 14px;
        color: #333;
    }
    QMainWindow, QDialog { background-color: #f0f2f5; }
    
    /* ZAKŁADKI */
    QTabWidget::pane { border: 1px solid #cfd8dc; background: white; border-radius: 4px; }
    QTabBar::tab { background: #e1e4e8; color: #455a64; padding: 10px 15px; border: 1px solid #cfd8dc; border-bottom: none; }
    QTabBar::tab:selected { background: white; color: #1976D2; font-weight: bold; border-bottom: 2px solid #1976D2; }
    
    /* NAPISY */
    QLabel { color: #263238; font-size: 13px; font-weight: bold; }
    
    /* POLA TEKSTOWE I NUMERYCZNE */
    QLineEdit, QTextEdit, QDoubleSpinBox, QSpinBox { 
        background: white; 
        color: #263238; 
        border: 1px solid #cfd8dc; 
        padding: 8px; 
        border-radius: 6px; 
        font-size: 14px; 
    }
    QLineEdit:focus, QTextEdit:focus, QDoubleSpinBox:focus { 
        border: 2px solid #1976D2; 
    }
    
    /* --- PRZYCISKI (GŁÓWNA DEFINICJA) --- */
    QPushButton { 
        background: #1976D2; 
        color: white; 
        border-radius: 6px; 
        padding: 10px 16px; 
        font-weight: bold; 
        font-size: 13px; 
        border: none; 
    }
    QPushButton:hover { background: #1565C0; }
    QPushButton:pressed { background: #0D47A1; }
    QPushButton:disabled { background: #b0bec5; color: #f5f5f5; }

    /* SPECJALNY PRZYCISK USUWANIA (Czerwony) */
    QPushButton#btn_delete, QPushButton[text="Usuń"], QPushButton[text="✕"], QPushButton[text="🗑️ Wyczyść"] {
        background: #e53935;
    }
    QPushButton#btn_delete:hover, QPushButton[text="Usuń"]:hover, QPushButton[text="✕"]:hover, QPushButton[text="🗑️ Wyczyść"]:hover {
        background: #c62828;
    }

    /* PRZYCISKI AKCJI W TABELI (Małe ikony) */
    QTableWidget QPushButton {
        padding: 4px;
        min-width: 25px;
        font-size: 12px;
        background: #f5f5f5;
        color: #333;
        border: 1px solid #cfd8dc;
    }
    QTableWidget QPushButton:hover { background: #e0e0e0; }
    
    /* WYJĄTEK DLA 'X' W TABELI */
    QTableWidget QPushButton[text="✕"] {
        color: white;
        background: #ef5350;
        border: none;
    }

    /* TABELA */
    QTableWidget { 
        background: white; 
        color: #263238; 
        gridline-color: #f0f2f5;
        border: 1px solid #cfd8dc; 
        selection-background-color: #E3F2FD;
        selection-color: #1976D2;
        outline: none;
    }
    QHeaderView::section { 
        background: #eceff1; 
        padding: 8px; 
        border: 1px solid #cfd8dc; 
        font-weight: bold; 
        color: #455a64;
    }
    
    QStatusBar { background: #eceff1; color: #455a64; font-weight: bold; }
"""

MAIN_STYLE = """
    QMainWindow { background-color: #f0f2f5; }
    
    /* PANEL BOCZNY */
    #SideMenu { 
        background-color: #263238; 
        min-width: 230px; 
        max-width: 230px; 
        border: none;
    }
    
    #SideMenu QLabel { 
        color: #ffffff; 
        font-weight: bold; 
        padding: 20px; 
        font-size: 18px; 
        background-color: #1a252b;
        border-bottom: 1px solid #37474f; 
        margin-bottom: 10px;
    }
    
    /* PRZYCISKI MENU */
    QPushButton#MenuBtn { 
        background: transparent; 
        color: #cfd8dc; 
        text-align: left; 
        padding-left: 20px;
        height: 50px;
        font-size: 15px;
        border: none;
        border-left: 4px solid transparent; /* Akcent przy zaznaczeniu */
    }
    
    QPushButton#MenuBtn:hover { 
        background: #37474f; 
        color: white; 
    }
    
    QPushButton#MenuBtn:checked { 
        background: #1e2a31; 
        color: #1976D2; 
        font-weight: bold;
        border-left: 4px solid #1976D2;
    }

    /* OBSZAR TREŚCI (Prawa strona) */
    #ContentArea {
        background-color: #f0f2f5;
        padding: 20px;
    }
    QTableWidget {
    font-size: 17px; /* Tutaj wpisz pożądany rozmiar dla danych w tabeli */
    }

    /* USTAWIENIA I TYTUŁY */
    #SettingsTitle { 
        font-size: 22px; 
        font-weight: bold; 
        color: #263238; 
        margin-bottom: 25px; 
    }
    
    #PathBox { 
        background: white; 
        padding: 20px; 
        border: 1px solid #cfd8dc; 
        border-radius: 10px; 
        color: #333; 
        font-size: 14px;
    }

    /* PRZYCISKI AKCJI GŁÓWNYCH */
    QPushButton#ActionBtn { 
        background: #1976D2; 
        color: white; 
        padding: 12px 25px; 
        border-radius: 8px; 
        font-weight: bold; 
        font-size: 14px;
        margin-top: 15px;
    }
    QPushButton#ActionBtn:hover { background: #1565C0; }

    /* PASKI PRZEWIJANIA (Scrollbars) - dla spójności */
    QScrollBar:vertical {
        border: none;
        background: #f0f2f5;
        width: 10px;
        margin: 0px;
    }
    QScrollBar::handle:vertical {
        background: #cfd8dc;
        min-height: 20px;
        border-radius: 5px;
    }
    QScrollBar::handle:vertical:hover {
        background: #b0bec5;
    }
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
        height: 0px;
    }

    /* Celujemy we wszystkie przyciski QPushButton wewnątrz modułów */
    QPushButton { 
        background-color: #1976D2; 
        color: white; 
        border: 1px solid #1565C0; /* Kluczowe: dodanie obramowania wymusza styl CSS */
        border-radius: 6px; 
        padding: 8px 16px; 
        font-weight: bold; 
        font-size: 13px;
        min-height: 30px;
    }

    QPushButton:hover { 
        background-color: #1565C0; 
        border: 1px solid #0D47A1;
    }

    QPushButton:pressed { 
        background-color: #0D47A1; 
    }

    /* PRZYCISK WYCZYŚĆ (Czerwony) - oparty na ikonach lub tekście */
    /* Jeśli używasz ikon, najlepiej nadać mu objectName w Pythonie */
    QPushButton[text*="Wyczyść"], QPushButton#btn_clear {
        background-color: #e53935;
        border: 1px solid #b71c1c;
    }

    QPushButton[text*="Wyczyść"]:hover {
        background-color: #d32f2f;
    }

    /* Styl dla małych przycisków strzałek (Góra/Dół) */
    /* Możemy je wyróżnić, żeby nie były wielkimi niebieskimi klocami */
    QPushButton[text="🔼"], QPushButton[text="🔽"] {
        background-color: #f5f5f5;
        color: #333;
        border: 1px solid #cfd8dc;
        min-width: 30px;
        padding: 4px;
    }

        QTableWidget QPushButton {
        background-color: #1976D2;
        color: white;
        border-radius: 4px;
        padding: 2px 8px;   /* Mniejszy padding góra/dół, żeby tekst nie był ucięty */
        margin: 0px;
        font-weight: bold;
        font-size: 11px;    /* Nieco mniejsza czcionka do tabeli */
        min-height: 22px;   /* Stała wysokość, która zmieści się w wierszu */
        border: 1px solid #1565C0;
    }

    /* Przycisk USUŃ w Archiwum (czerwony) */
    QTableWidget QPushButton[text="Usuń"] {
        background-color: #e53935;
        border: 1px solid #b71c1c;
    }

    QTableWidget QPushButton[text="Usuń"]:hover {
        background-color: #c62828;
    }

    /* Przycisk PRZYWRÓĆ (opcjonalnie inny kolor, np. zielony lub zostaw niebieski) */
    QTableWidget QPushButton[text="Przywróć"]:hover {
        background-color: #1565C0;
    }

 /* --- MINI KALKULATOR W PANELU BOCZNYM --- */

/* Kontener główny kalkulatora */
#CalcBase {
    background-color: #1a252b;
    border-top: 1px solid #37474f;
    padding: 12px 10px;
    margin-top: 10px;
}

/* Wyświetlacz (pole tekstowe) */
#CalcDisplay {
    background-color: #263238;
    color: #ffffff;
    border: 1px solid #455a64;
    border-radius: 4px;
    padding: 8px;
    font-size: 18px;
    margin-bottom: 10px;
    font-family: 'Consolas', 'Monaco', monospace;
}

/* Wspólny styl dla wszystkich przycisków kalkulatora */
#CalcBase QPushButton#CalcBtn {
    background-color: #37474f;
    color: #cfd8dc;
    border: 1px solid #455a64;
    border-radius: 4px;
    font-size: 14px;
    font-weight: bold;
    padding: 0px;
    margin: 0px;
}

/* Efekt najechania na przycisk */
#CalcBase QPushButton#CalcBtn:hover {
    background-color: #455a64;
    color: #ffffff;
    border: 1px solid #1976D2;
}

/* Efekt kliknięcia */
#CalcBase QPushButton#CalcBtn:pressed {
    background-color: #1976D2;
    color: #ffffff;
}

/* Styl dla przycisku czyszczenia (C) */
#CalcBase QPushButton#CalcBtn[text="C"] {
    color: #ff8a65;
}

/* Styl dla operatorów (+, -, *, /) */
#CalcBase QPushButton#CalcBtn[text="+"], 
#CalcBase QPushButton#CalcBtn[text="-"], 
#CalcBase QPushButton#CalcBtn[text="*"], 
#CalcBase QPushButton#CalcBtn[text="/"] {
    color: #64b5f6;
}

/* Przycisk '=' jako główny akcent (szeroki na dole) */
#CalcBase QPushButton#CalcBtn[text="="] {
    background-color: #1976D2;
    color: #ffffff;
    border: 1px solid #1565C0;
    font-size: 18px;
}

#CalcBase QPushButton#CalcBtn[text="="]:hover {
    background-color: #1565C0;
}


"""