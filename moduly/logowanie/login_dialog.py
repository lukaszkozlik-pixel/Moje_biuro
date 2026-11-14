
from PySide6.QtWidgets import (QApplication, QDialog, QLabel, QLineEdit,
                               QPushButton, QVBoxLayout, QMessageBox)


from style import MODULE_STYLE

class LoginDialog(QDialog):
    def __init__(self, is_new=False):
        super().__init__()
        self.setWindowTitle("Logowanie" if not is_new
                            else "Tworzenie nowej bazy")
        self.setFixedSize(350, 220 if is_new else 180)
        self.setStyleSheet(MODULE_STYLE)
        self.password = None
        self.is_new = is_new
        QApplication.setStyle("Fusion")
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(f"<b>{'USTAL HASŁO DOSTĘPU' if self.is_new else 'PODAJ HASŁO'}</b>"))
        self.edit1 = QLineEdit()
        self.edit1.setEchoMode(QLineEdit.Password)
        self.edit1.setPlaceholderText("Hasło...")
        layout.addWidget(self.edit1)

        if self.is_new:
            self.edit2 = QLineEdit()
            self.edit2.setEchoMode(QLineEdit.Password)
            self.edit2.setPlaceholderText("Powtórz hasło...")
            layout.addWidget(self.edit2)

        btn = QPushButton("ZALOGUJ" if not self.is_new else "UTWÓRZ BAZĘ")
        btn.setFixedHeight(40)
        btn.clicked.connect(self.check_login)
        layout.addWidget(btn)

    def check_login(self):
        p1 = self.edit1.text()
        if self.is_new:
            if p1 != self.edit2.text() or len(p1) < 1:
                QMessageBox.warning(self, "Błąd",
                                    "Hasła muszą być identyczne!")
                return
        elif len(p1) < 1:
            return

        self.password = p1
        self.accept()
