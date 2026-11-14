# app_config.py
import os
import json

APP_NAME = "MojeBiuro"

def get_app_config_dir():
    """Zwraca systemowy katalog na pliki konfiguracyjne aplikacji."""
    if os.name == 'nt':  # Windows
        base_dir = os.environ.get('APPDATA', os.path.expanduser('~'))
    else:  # Linux / Unix
        base_dir = os.environ.get('XDG_CONFIG_HOME', os.path.expanduser('~/.config'))

    config_dir = os.path.join(base_dir, APP_NAME)
    os.makedirs(config_dir, exist_ok=True)
    return config_dir

def get_config_file_path():
    return os.path.join(get_app_config_dir(), "config.json")

def get_db_path():
    """Pobiera ścieżkę bazy danych z pliku config.json lub zwraca domyślną."""
    config_file = get_config_file_path()

    # Domyślna ścieżka: systemowy katalog ustawień /MojeBiuro/dane/core.db
    default_db_dir = os.path.join(get_app_config_dir(), "dane")
    default_db_path = os.path.join(default_db_dir, "core.db")

    if os.path.exists(config_file):
        try:
            with open(config_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                db_path = data.get("db_path")
                if db_path:
                    return db_path
        except Exception as e:
            print(f"Błąd podczas odczytu config.json: {e}")

    return default_db_path

def set_db_path(new_path):
    """Zapisuje nową ścieżkę do bazy w config.json."""
    config_file = get_config_file_path()
    config_data = {}

    if os.path.exists(config_file):
        try:
            with open(config_file, 'r', encoding='utf-8') as f:
                config_data = json.load(f)
        except Exception:
            config_data = {}

    config_data["db_path"] = new_path

    with open(config_file, 'w', encoding='utf-8') as f:
        json.dump(config_data, f, ensure_ascii=False, indent=4)
