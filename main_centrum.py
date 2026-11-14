# main_centrum.py
import sys
import os

from PySide6.QtWidgets import (QApplication, QMainWindow,
                               QStackedWidget,
                               QWidget, QHBoxLayout, QVBoxLayout,
                               QPushButton, QLabel,
                               QMessageBox, QFileDialog)
from PySide6.QtCore import Qt, QUrl, QTimer
from PySide6.QtGui import QIcon, QDesktopServices
from style import MAIN_STYLE



# --- POPRAWKA DLA CHROMEOS (Wayland/X11) ---
# Wykonujemy tylko, jeśli system operacyjny to Linux / ChromeOS
# if sys.platform.startswith("linux"):
    # os.environ["QT_QPA_PLATFORM"] = "xcb"
    # os.environ["QT_QUICK_BACKEND"] = "software"
    # os.environ["QT_X11_NO_MITSHM"] = "1"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROGRAM_IKON_PATH = os.path.join(BASE_DIR, "icon.png")





# Import modułów
try:
    from moduly.backup.backup import make_daily_backup
    from moduly.logowanie.login_dialog import LoginDialog
    from database_manager import get_database
    from moduly.dziennik.dziennik_widget import DziennikModule
    from moduly.remament.remament_widget import RemanentModule
    from moduly.wycena.wycena_widget import WycenaModule
    from moduly.notatki.notatki import TodoWidget
    from moduly.kalendarz.kalendarz_widget import MobileCalendarModule
    from moduly.ustawienia.ustawienia_widget import UstawieniaModule
    from app_config import get_db_path, set_db_path
    from style import MAIN_STYLE
except ImportError as e:
    print(f"Nie można załadować modułów: {e}")
    sys.exit(1)


class MainDashboard(QMainWindow):

    def __init__(self, main_password):
        super().__init__()
        self.setWindowTitle("Moje Biuro")
        self.setWindowIcon(QIcon(PROGRAM_IKON_PATH))
        self.setStyleSheet(MAIN_STYLE)

        self.main_password = main_password

        # Inicjalizacja bazy danych za pomocą zaktualizowanej funkcji
        self.db = get_database(password=self.main_password)

        # GŁÓWNY WIDGET
        central = QWidget()
        self.setCentralWidget(central)
        self.main_layout = QHBoxLayout(central)
        self.main_layout.setContentsMargins(0, 0, 0, 0)
        self.main_layout.setSpacing(0)

        # 1. MENU BOCZNE
        self.sidebar = QWidget()
        self.sidebar.setObjectName("SideMenu")
        self.side_layout = QVBoxLayout(self.sidebar)
        self.side_layout.setContentsMargins(0, 0, 0, 0)
        self.side_layout.setSpacing(0)

        self.side_layout.addWidget(QLabel(" APLIKACJE"))

        self.btn_dziennik = QPushButton("📝 Dziennik Prac")
        self.btn_dziennik.setObjectName("MenuBtn")
        self.btn_dziennik.setCheckable(True)
        self.btn_dziennik.setAutoExclusive(True)

        self.btn_remanent = QPushButton("📦 Remanent")
        self.btn_remanent.setObjectName("MenuBtn")
        self.btn_remanent.setCheckable(True)
        self.btn_remanent.setAutoExclusive(True)

        self.btn_wycena = QPushButton("🧮 Wycena")
        self.btn_wycena.setObjectName("MenuBtn")
        self.btn_wycena.setCheckable(True)
        self.btn_wycena.setAutoExclusive(True)

        self.btn_todo = QPushButton("☑️ Do zrobienia")
        self.btn_todo.setObjectName("MenuBtn")
        self.btn_todo.setCheckable(True)
        self.btn_todo.setAutoExclusive(True)
        
        self.btn_mob_kalendarz = QPushButton("📅 Kalendarz")
        self.btn_mob_kalendarz.setObjectName("MenuBtn")
        self.btn_mob_kalendarz.setCheckable(True)
        self.btn_mob_kalendarz.setAutoExclusive(True)
        


        self.btn_settings = QPushButton("🛠️ Ustawienia")
        self.btn_settings.setObjectName("MenuBtn")
        self.btn_settings.setCheckable(True)
        self.btn_settings.setAutoExclusive(True)

        self.side_layout.addWidget(self.btn_dziennik)
        self.side_layout.addWidget(self.btn_remanent)
        self.side_layout.addWidget(self.btn_wycena)
        self.side_layout.addWidget(self.btn_todo)
        self.side_layout.addWidget(self.btn_mob_kalendarz)
        self.side_layout.addSpacing(50)

        # KONTENER NA LINKI WWW
        self.web_container = QWidget()
        self.web_layout = QVBoxLayout(self.web_container)
        self.web_layout.setContentsMargins(0, 0, 0, 0)
        self.web_layout.setSpacing(0)
        self.side_layout.addWidget(self.web_container)

        self.side_layout.addStretch()
        self.side_layout.addWidget(self.btn_settings)
        self.main_layout.addWidget(self.sidebar)

        self.web_buttons = []
        self.refresh_web_buttons()

        # 2. KONTENER TREŚCI
        self.stack = QStackedWidget()
        self.main_layout.addWidget(self.stack)

        self.modul_dziennik = DziennikModule(self.db)
        self.stack.addWidget(self.modul_dziennik)

        self.modul_remanent = RemanentModule(self.db)
        self.stack.addWidget(self.modul_remanent)

        self.modul_wycena = WycenaModule(self.db)
        self.stack.addWidget(self.modul_wycena)

        self.modul_todo = TodoWidget(self)
        self.stack.addWidget(self.modul_todo)
        
        self.modul_mob_kalendarz = MobileCalendarModule(self.db)
        self.stack.addWidget(self.modul_mob_kalendarz)

        self.modul_ustawienia = UstawieniaModule(self.db)
        self.modul_ustawienia.settings_changed.connect(self.modul_remanent.load_data)
        self.modul_ustawienia.spin_tax.valueChanged.connect(self.modul_wycena.update_tax_setting)
        self.modul_ustawienia.links_changed.connect(self.refresh_web_buttons)

        self.stack.addWidget(self.modul_ustawienia)

        self.btn_dziennik.clicked.connect(lambda: self.stack.setCurrentIndex(0))
        self.btn_remanent.clicked.connect(lambda: self.stack.setCurrentIndex(1))
        self.btn_wycena.clicked.connect(lambda: self.stack.setCurrentIndex(2))
        self.btn_todo.clicked.connect(lambda: self.stack.setCurrentIndex(3))
        self.btn_mob_kalendarz.clicked.connect(lambda: self.stack.setCurrentIndex(4))
        self.btn_settings.clicked.connect(lambda: self.stack.setCurrentIndex(5))

        self.stack.setCurrentIndex(3)
        self.btn_todo.setChecked(True)

    def refresh_web_buttons(self):
        for btn in self.web_buttons:
            self.web_layout.removeWidget(btn)
            btn.deleteLater()
        self.web_buttons.clear()

        web_links = self.db.load_web_links()

        if not web_links:
            web_links = self.db.load_web_links()

        for name, url in web_links:
            btn = QPushButton(f"🌐 {name}")
            btn.setObjectName("MenuBtn")
            btn.setCheckable(True)
            btn.setAutoExclusive(True)
            btn.clicked.connect(lambda checked=False, u=url: self.open_webpage(u))

            self.web_layout.addWidget(btn)
            self.web_buttons.append(btn)

    def open_webpage(self, site):
        QDesktopServices.openUrl(QUrl(site))

    def closeEvent(self, event):
        msg_box = QMessageBox(self)
        msg_box.setWindowTitle('Zamykanie systemu')
        msg_box.setIcon(QMessageBox.Question)

        msg_box.setText("<b style='font-size: 16px; color: #2c3e50;'>Czy na pewno chcesz wyjść?</b>")
        msg_box.setInformativeText("Wszystkie aktywne połączenia z bazami danych<br>zostaną bezpiecznie zakończone.")

        yes_button = msg_box.addButton("Zamknij aplikację", QMessageBox.YesRole)
        no_button = msg_box.addButton("Anuluj", QMessageBox.NoRole)
        msg_box.setDefaultButton(no_button)

        msg_box.setStyleSheet(msg_box.styleSheet())
        msg_box.exec()

        if msg_box.clickedButton() == yes_button:
            try:
                if hasattr(self, 'db') and self.db:
                    self.db.close()
            except Exception as e:
                print(f"Error closing database connections: {e}")

            event.accept()
        else:
            event.ignore()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setApplicationName("Moje Biuro")
    app.setDesktopFileName("Moje Biuro")

    app_icon_path = os.path.join(BASE_DIR, "icon.png")
    if os.path.exists(app_icon_path):
        app.setWindowIcon(QIcon(app_icon_path))

    # Dynamiczne pobranie ścieżki (z config.json)
    db_file_path = get_db_path()

    # 1. KROK DECYZYJNY: Sprawdzamy czy pod wskazanym adresem jest baza
    if not os.path.exists(db_file_path):
        msg = QMessageBox()
        msg.setWindowTitle("Wybór lokalizacji bazy danych")
        msg.setIcon(QMessageBox.Information)
        msg.setText("Nie znaleziono bazy danych w obecnej lokalizacji.\n\n"
                    "Jeśli używasz aplikacji po raz pierwszy, możesz użyć domyślnych ustawień.\n"
                    "Jeśli migrujesz dane z innego komputera (np. przez Syncthing), wskaż plik z istniejącą bazą.\n\n"
                    f"Domyślna ścieżka to:\n{db_file_path}")

        btn_custom = msg.addButton("Wskaż własną lokalizację...", QMessageBox.ActionRole)
        btn_default = msg.addButton("Użyj domyślnej", QMessageBox.AcceptRole)
        msg.exec()

        if msg.clickedButton() == btn_custom:
            # Używamy DontConfirmOverwrite, aby system nie pytał "Czy chcesz nadpisać plik?"
            # w sytuacji, gdy użytkownik wybiera ISTNIEJĄCĄ bazę do migracji.
            file_path, _ = QFileDialog.getSaveFileName(
                None,
                "Wskaż istniejącą lub utwórz nową bazę (np. core.db)",
                db_file_path,
                "Bazy SQLite/SQLCipher (*.db *.sqlite);;Wszystkie pliki (*)",
                options=QFileDialog.DontConfirmOverwrite
            )
            if file_path:
                db_file_path = file_path
                set_db_path(db_file_path)

    # 2. PONOWNE SPRAWDZENIE: Zależnie od tego, co użytkownik wybrał wyżej
    db_exists = os.path.exists(db_file_path)
    authenticated = False
    user_password = None

    # Jeśli pod wybranym adresem nie ma pliku -> Tworzymy nową bazę
    if not db_exists:
        login = LoginDialog(is_new=True)
        if login.exec():
            user_password = login.password
            try:
                get_database(db_path=db_file_path, password=user_password)
                authenticated = True
            except Exception as e:
                QMessageBox.critical(None, "Błąd", f"Nie udało się utworzyć bazy danych: {e}")
                sys.exit(1)
        else:
            sys.exit(0)

    # Jeśli plik już istnieje (był tam od początku lub użytkownik właśnie wskazał plik z Syncthing)
    else:
        make_daily_backup(db_file_path, max_backups=10)

        while not authenticated:
            login = LoginDialog(is_new=False)
            if login.exec():
                user_password = login.password
                try:
                    get_database(db_path=db_file_path, password=user_password)
                    authenticated = True
                except ValueError as ve:
                    # Wykrywamy konkretnie błąd hasła lub tokenu
                    if "Błędne hasło" in str(ve):
                        QMessageBox.warning(None, "Błąd logowania", "Nieprawidłowe hasło! Spróbuj ponownie.")
                    else:
                        # Inny ValueError (np. uszkodzona struktura bazy) - pokaż go w całości!
                        QMessageBox.critical(None, "Błąd bazy danych", f"Wystąpił błąd bazy:\n{str(ve)}")
                        sys.exit(1)
                except Exception as e:
                    # WSZYSTKIE INNE BŁĘDY (np. błędy SQL, składni, systemowe) 
                    # Zostaną od razu wyświetlone użytkownikowi, zamiast chować się za "złym hasłem"
                    QMessageBox.critical(
                        None, 
                        "Krytyczny błąd techniczny", 
                        f"Wystąpił nieoczekiwany błąd w kodzie lub bazie:\n\n{str(e)}"
                    )
                    sys.exit(1)
            else:
                sys.exit(0)

    # 3. URUCHOMIENIE INTERFEJSU
    if authenticated:
        window = MainDashboard(user_password)
        window.showMaximized()
        QTimer.singleShot(500, window.modul_dziennik.check_previous_month_report)  # sprawdzenie czy raport miesięczny jest wygenerowany
        sys.exit(app.exec())
