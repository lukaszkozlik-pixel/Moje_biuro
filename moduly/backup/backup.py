# moduly/backup/backup.py
import os
import shutil
import datetime
from app_config import get_app_config_dir

def make_daily_backup(db_file_path, max_backups=10):
    """
    Tworzy kopię zapasową pliku bazy danych przed zalogowaniem.
    - Wykonuje max 1 kopię dziennie (na podstawie daty YYYY-MM-DD).
    - Utrzymuje w lokalnym katalogu aplikacji maksymalnie max_backups plików.
    """
    # Jeśli baza jeszcze nie istnieje (np. pierwsze uruchomienie), nic nie robimy
    if not os.path.exists(db_file_path):
        return

    try:
        # ZMIANA: Backupy lądują zawsze w lokalnym folderze aplikacji,
        # dzięki czemu Syncthing nie będzie ich niepotrzebnie synchronizował.
        backup_dir = os.path.join(get_app_config_dir(), "backups")
        os.makedirs(backup_dir, exist_ok=True)

        # 1. Określamy dzisiejszą datę
        today_str = datetime.datetime.now().strftime("%Y-%m-%d")
        expected_filename = f"core_backup_{today_str}.db"
        target_path = os.path.join(backup_dir, expected_filename)

        # 2. Sprawdzamy, czy kopia z dzisiejszego dnia już istnieje
        if os.path.exists(target_path):
            # Dzisiejsza kopia już została zrobiona przy wcześniejszym uruchomieniu
            return

        # 3. Kopiujemy plik fizycznie (baza jest w stanie spoczynku przed logowaniem)
        shutil.copy2(db_file_path, target_path)

        # 4. Porządkowanie: zostawiamy tylko N najnowszych kopii
        backups = sorted([
            os.path.join(backup_dir, f) for f in os.listdir(backup_dir)
            if f.startswith("core_backup_") and f.endswith(".db")
        ], key=os.path.getmtime)

        while len(backups) > max_backups:
            oldest = backups.pop(0)
            try:
                os.remove(oldest)
            except OSError:
                pass

    except Exception as e:
        print(f"Ostrzeżenie: Nie udało się wykonać automatycznej kopii zapasowej: {e}")
