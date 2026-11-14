# database_manager.py
from contextlib import contextmanager
from datetime import datetime
import os
import sqlite3
import base64

from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

from app_config import get_db_path

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

def _derive_key(password: str, salt: bytes) -> bytes:
    """Generuje bezpieczny klucz szyfrujący z hasła i soli za pomocą PBKDF2."""
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=100_000,
    )
    return base64.urlsafe_b64encode(kdf.derive(password.encode()))


class DatabaseManager:
    _instance = None

    def __new__(cls, db_path=None, password=None):
        if cls._instance is None:
            instance = super(DatabaseManager, cls).__new__(cls)
            if db_path is None:
                db_path = get_db_path()

            db_dir = os.path.dirname(os.path.abspath(db_path))
            os.makedirs(db_dir, exist_ok=True)

            instance.db_path = db_path
            instance.password = password
            instance.temp_db_path = db_path + ".tmp"

            try:
                # 1. Wczytaj lub odszyfruj dane z pliku
                if os.path.exists(db_path) and os.path.getsize(db_path) > 0:
                    with open(db_path, "rb") as f:
                        content = f.read()

                    # Sprawdź, czy plik jest surową bazą SQLite (nagłówek 'SQLite format 3')
                    if content.startswith(b"SQLite format 3"):
                        # Nowo podpięty, niezaszyfrowany plik -> szyfrujemy go przy pierwszym starcie
                        instance.salt = os.urandom(16)
                        instance.key = _derive_key(password, instance.salt)
                        raw_db_bytes = content
                    else:
                        # Plik zaszyfrowany (pierwsze 16 bajtów to salt)
                        if len(content) < 16:
                            raise ValueError("Plik bazy danych jest uszkodzony.")
                        instance.salt = content[:16]
                        encrypted_data = content[16:]
                        instance.key = _derive_key(password, instance.salt)

                        try:
                            fernet = Fernet(instance.key)
                            raw_db_bytes = fernet.decrypt(encrypted_data)
                        except InvalidToken:
                            raise ValueError("Błędne hasło!")
                else:
                    # Plik jeszcze nie istnieje -> twórz nową bazę
                    instance.salt = os.urandom(16)
                    instance.key = _derive_key(password, instance.salt)
                    raw_db_bytes = b""

                # 2. Zapisz odszyfrowane bajty do pliku roboczego
                with open(instance.temp_db_path, "wb") as f:
                    f.write(raw_db_bytes)

                # 3. Połącz się standardowym modułem sqlite3
                instance.conn = sqlite3.connect(instance.temp_db_path, timeout=10)
                instance.conn.row_factory = sqlite3.Row

                cursor = instance.conn.cursor()
                cursor.execute("PRAGMA journal_mode = WAL")
                cursor.execute("PRAGMA synchronous = NORMAL")

                instance._init_tables()
                instance.save_to_disk()

                cls._instance = instance

            except Exception as e:
                if hasattr(instance, 'conn') and instance.conn:
                    instance.conn.close()
                if os.path.exists(instance.temp_db_path):
                    try:
                        os.remove(instance.temp_db_path)
                    except Exception:
                        pass
                cls._instance = None
                raise e

        return cls._instance

    def save_to_disk(self):
        """Szyfruje roboczą bazę danych i zapisuje ją pod docelową ścieżką."""
        if not hasattr(self, 'temp_db_path') or not os.path.exists(self.temp_db_path):
            return

        try:
            cur = self.conn.cursor()
            cur.execute("PRAGMA wal_checkpoint(FULL)")
            cur.close()
        except Exception:
            pass

        with open(self.temp_db_path, "rb") as f:
            raw_bytes = f.read()

        fernet = Fernet(self.key)
        encrypted_data = fernet.encrypt(raw_bytes)

        with open(self.db_path, "wb") as f:
            f.write(self.salt + encrypted_data)

    def _init_tables(self):
        """Tworzy tabele jeśli nie istnieją"""
        cursor = self.conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                date TEXT NOT NULL,
                address TEXT,
                revenue REAL DEFAULT 0,
                cost REAL DEFAULT 0,
                description_html TEXT,
                category TEXT
            )""")

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS inventory (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                year INTEGER NOT NULL,
                lp INTEGER,
                name TEXT NOT NULL,
                unit TEXT,
                purchase_price REAL DEFAULT 0,
                quantity REAL DEFAULT 0,
                actual_quantity REAL DEFAULT 0,
                value REAL DEFAULT 0,
                image_path TEXT
            )""")
            
        # 👇 BEZPIECZNA MIGRACJA: Dodaje kolumnę image_path, jeśli baza już istniała bez niej
        try:
            cursor.execute("ALTER TABLE inventory ADD COLUMN image_path TEXT;")
        except sqlite3.OperationalError:
            pass  # Kolumna już istnieje, więc SQLite zgłosi błąd, który tu po prostu ignorujemy

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS valuations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                client_data TEXT,
                item_name TEXT,
                purchase_price REAL DEFAULT 0,
                margin REAL DEFAULT 0,
                sale_price REAL DEFAULT 0,
                quantity REAL DEFAULT 0,
                total_value REAL DEFAULT 0,
                notes TEXT,
                position_order INTEGER DEFAULT 0
            )""")

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS valuations_archive (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                archive_date TEXT,
                client_address TEXT,
                items_json TEXT,
                total_value REAL
            )""")

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT
            )""")

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS web_links (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT,
                url TEXT,
                sort_order INTEGER DEFAULT 0
            )""")
            
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS mobile_calendar (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL,
                title TEXT,
                phone TEXT,
                description TEXT,
                raw_data TEXT
            )""")
            
        # Bezpieczna migracja kolumny phone, jeśli tabela już istniała
        try:
            cursor.execute("ALTER TABLE mobile_calendar ADD COLUMN phone TEXT;")
        except sqlite3.OperationalError:
            pass
            
        try:
            cursor.execute("ALTER TABLE mobile_calendar ADD COLUMN allday INTEGER DEFAULT 0;")
        except sqlite3.OperationalError:
            pass
            
        try:
            cursor.execute("ALTER TABLE mobile_calendar ADD COLUMN typ TEXT DEFAULT 'sluzbowy';")
        except sqlite3.OperationalError:
            pass

        
            
            
        
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_trans_date ON transactions(date)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_inv_year ON inventory(year)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_val_arch_date ON valuations_archive(archive_date)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_mob_cal_date ON mobile_calendar(date)")

        self.conn.commit()

    @contextmanager
    def get_cursor(self):
        cur = self.conn.cursor()
        try:
            yield cur
            self.conn.commit()
            self.save_to_disk()
        except Exception as e:
            self.conn.rollback()
            raise e
        finally:
            cur.close()

    def close(self):
        """Zamyka połączenie, zapisuje zaszyfrowaną bazę i kasuje instancję Singletona."""
        if hasattr(self, 'conn') and self.conn:
            try:
                self.save_to_disk()
                self.conn.close()
            except Exception:
                pass
            finally:
                self.conn = None

        if hasattr(self, 'temp_db_path') and os.path.exists(self.temp_db_path):
            try:
                os.remove(self.temp_db_path)
            except Exception:
                pass
            for ext in ['.tmp-wal', '.tmp-shm']:
                p = self.db_path + ext
                if os.path.exists(p):
                    try:
                        os.remove(p)
                    except Exception:
                        pass

        DatabaseManager._instance = None

    # =======================================================
    # METODY TRANSAKCJE (dziennik)
    # =======================================================

    def get_entries_for_date(self, date_str):
        with self.get_cursor() as cur:
            cur.execute("""
                SELECT address, revenue, cost, description_html, id
                FROM transactions WHERE date = ?
            """, (date_str,))
            return cur.fetchall()

    def add_entry(self, date, address, revenue, cost, description_html):
        category = self._categorize_address(address)
        with self.get_cursor() as cur:
            cur.execute("""
                INSERT INTO transactions (date, address, revenue, cost, description_html, category)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (date, address, revenue, cost, description_html, category))
            return cur.lastrowid

    def update_entry(self, entry_id, date_str, address, revenue, cost, description_html):
        category = self._categorize_address(address)
        with self.get_cursor() as cur:
            cur.execute("""
                UPDATE transactions
                SET date=?, address=?, revenue=?, cost=?, description_html=?, category=?
                WHERE id=?
            """, (date_str, address, revenue, cost, description_html, category, entry_id))
            
    def delete_entry(self, entry_id):
        with self.get_cursor() as cur:
            cur.execute("DELETE FROM transactions WHERE id=?", (entry_id,))

    def get_monthly_totals(self, year_month):
        with self.get_cursor() as cur:
            cur.execute("""
                SELECT SUM(revenue), SUM(cost)
                FROM transactions WHERE date LIKE ?
            """, (f"{year_month}%",))
            result = cur.fetchone()
            return (result[0] or 0, result[1] or 0)

    def get_yearly_report(self, year):
        report = []
        for month in range(1, 13):
            month_str = f"{year}-{month:02d}"
            income, cost = self.get_monthly_totals(month_str)
            report.append((month_str, income, cost, income - cost))
        return report

    def search_by_address(self, search_text):
        with self.get_cursor() as cur:
            cur.execute("""
                SELECT address, revenue, cost, description_html, id, date
                FROM transactions
                WHERE address LIKE ?
                ORDER BY date DESC
            """, (f"%{search_text}%",))
            return cur.fetchall()

    def get_all_descriptions_for_month(self, year_month):
        with self.get_cursor() as cur:
            cur.execute("SELECT description_html FROM transactions WHERE date LIKE ?",
                       (f"{year_month}%",))
            return [row[0] for row in cur.fetchall() if row[0]]

    def get_event_types_by_date(self):
        events_dict = {}
        with self.get_cursor() as cur:
            cur.execute("SELECT date, revenue, cost, LOWER(address) FROM transactions")
            for data, revenue, cost, address in cur.fetchall():
                if data not in events_dict:
                    events_dict[data] = set()

                addr_str = address or ""
                if "zus" in addr_str:
                    events_dict[data].add("zus")
                if revenue and revenue > 0:
                    events_dict[data].add("przychod")
                if cost and cost > 0:
                    events_dict[data].add("koszt")
                if not (events_dict[data]):
                    events_dict[data].add("inne")
        return events_dict

    def _categorize_address(self, address):
        if not address:
            return "inne"
        addr_lower = address.lower()
        if "zus" in addr_lower:
            return "zus"
        return "inne"

    def is_monthly_report_generated(self, year_month_str):
        with self.get_cursor() as cur:
            cur.execute("""
                SELECT COUNT(*) FROM transactions
                WHERE date LIKE ? AND address LIKE 'RAPORT MIESIĘCZNY%'
            """, (f"{year_month_str}%",))
            result = cur.fetchone()
            return (result[0] or 0) > 0

    # =======================================================
    # METODY INWENTARZ (remanent)
    # =======================================================

    def get_inventory_items(self, year):
        with self.get_cursor() as cur:
            cur.execute("SELECT * FROM inventory WHERE year = ? ORDER BY lp ASC", (year,))
            return cur.fetchall()

    def add_inventory_item(self, data_dict):
        with self.get_cursor() as cur:
            cur.execute("""
                INSERT INTO inventory (year, lp, name, unit, purchase_price, quantity,
                                      actual_quantity, value, image_path)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                data_dict['rok'], data_dict['lp'], data_dict['nazwa'],
                data_dict['jedn'], data_dict['cena'], data_dict['ilosc'],
                data_dict['stan_fakt'], data_dict['wartosc'], data_dict.get('image_path', '')
            ))

    def update_inventory_item(self, item_id, d):
        with self.get_cursor() as cur:
            cur.execute("""
                UPDATE inventory SET name=?, unit=?, purchase_price=?, quantity=?,
                                    actual_quantity=?, value=?, image_path=?
                WHERE id=?
            """, (d['nazwa'], d['jedn'], d['cena'], d['ilosc'],
                  d['stan_fakt'], d['wartosc'], d.get('image_path', ''), item_id))

    def delete_inventory_item(self, item_id):
        with self.get_cursor() as cur:
            cur.execute("DELETE FROM inventory WHERE id=?", (item_id,))

    def update_inventory_lps(self, items_list):
        with self.get_cursor() as cur:
            for new_lp, item_id in enumerate(items_list, 1):
                cur.execute("UPDATE inventory SET lp = ? WHERE id = ?", (new_lp, item_id))

    # =======================================================
    # METODY WYCENA
    # =======================================================

    def get_valuation_items(self):
        with self.get_cursor() as cur:
            cur.execute("SELECT * FROM valuations ORDER BY position_order ASC, id ASC")
            return cur.fetchall()

    def add_valuation_item(self, d):
        with self.get_cursor() as cur:
            cur.execute("""
                INSERT INTO valuations (client_data, item_name, purchase_price, margin,
                                       sale_price, quantity, total_value, notes, position_order)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (d.get('client_data', ''), d['nazwa'], d['zakup'], d.get('marza', 0),
                  d['cena_j'], d['ilosc'], d.get('wartosc', 0), d.get('uwagi', ''),
                  d.get('pozycja', 0)))

    def update_valuation_item(self, item_id, d):
        with self.get_cursor() as cur:
            cur.execute("""
                UPDATE valuations SET item_name=?, purchase_price=?, margin=?,
                                     sale_price=?, quantity=?, total_value=?,
                                     notes=?
                WHERE id=?
            """, (d['nazwa'], d['zakup'], d.get('marza', 0), d['cena_j'],
                  d['ilosc'], d.get('wartosc', 0), d.get('uwagi', ''), item_id))

    def delete_valuation_item(self, item_id):
        with self.get_cursor() as cur:
            cur.execute("DELETE FROM valuations WHERE id=?", (item_id,))

    def delete_all_valuation_current(self):
        with self.get_cursor() as cur:
            cur.execute("DELETE FROM valuations")

    def save_valuation_to_archive(self, adres, towary, suma):
        with self.get_cursor() as cur:
            data_str = datetime.now().strftime("%d.%m.%Y %H:%M")
            cur.execute("""
                INSERT INTO valuations_archive (archive_date, client_address, items_json, total_value)
                VALUES (?, ?, ?, ?)
            """, (data_str, adres, towary, suma))

    def get_valuation_archive(self):
        with self.get_cursor() as cur:
            cur.execute("SELECT * FROM valuations_archive ORDER BY id DESC")
            return cur.fetchall()

    def delete_from_valuation_archive(self, idx):
        with self.get_cursor() as cur:
            cur.execute("DELETE FROM valuations_archive WHERE id=?", (idx,))

    def update_valuation_positions_bulk(self, mapping):
        with self.get_cursor() as cur:
            cur.executemany("UPDATE valuations SET position_order = ? WHERE id = ?", mapping)
            
    def update_valuation_in_archive(self, idx, adres, items_json, total_value):
        with self.get_cursor() as cur:
            data_str = datetime.now().strftime("%d.%m.%Y %H:%M")
            cur.execute("""
                UPDATE valuations_archive 
                SET archive_date=?, client_address=?, items_json=?, total_value=?
                WHERE id=?
            """, (data_str, adres, items_json, total_value, idx))

    # =======================================================
    # METODY KONFIGURACJA
    # =======================================================

    def save_setting(self, key, value):
        with self.get_cursor() as cur:
            cur.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)",
                       (key, str(value)))

    def get_setting(self, key, default=None):
        with self.get_cursor() as cur:
            cur.execute("SELECT value FROM settings WHERE key = ?", (key,))
            result = cur.fetchone()
            return result[0] if result else default

    def load_web_links(self):
        with self.get_cursor() as cur:
            cur.execute("SELECT name, url FROM web_links ORDER BY sort_order")
            return [(row[0], row[1]) for row in cur.fetchall()]

    def save_web_links(self, links):
        with self.get_cursor() as cur:
            cur.execute("DELETE FROM web_links")
            for i, (name, url) in enumerate(links):
                cur.execute("INSERT INTO web_links (name, url, sort_order) VALUES (?, ?, ?)",
                           (name, url, i))

    def change_password(self, current_password, new_password):
        if current_password != self.password:
            raise ValueError("Aktualne hasło jest nieprawidłowe!")

        if not new_password or len(new_password) < 1:
            raise ValueError("Nowe hasło nie może być puste!")

        self.salt = os.urandom(16)
        self.key = _derive_key(new_password, self.salt)
        self.password = new_password

        self.save_to_disk()
        
    # =======================================================
    # METODY Kalendarza
    # =======================================================
        
    def import_mobile_calendar_json(self, json_path):
        """Importuje dane kalendarza/wizyt z mobilnego JSON-a."""
        import json
        if not os.path.exists(json_path):
            return 0

        try:
            with open(json_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
        except Exception as e:
            print(f"Błąd odczytu pliku JSON kalendarza: {e}")
            return 0

        imported_count = 0
        wizyty = data.get('wizyty', [])

        with self.get_cursor() as cur:
            for w in wizyty:
                date = w.get('data')
                title = w.get('adres', 'Brak adresu / Tytułu')
                
                # POPRAWKA: Pobieramy numer telefonu z klucza 'klient' (zgodnie z PWA) lub 'telefon'
                phone = w.get('klient', w.get('telefon', ''))
                
                desc = w.get('opis', '')
                event_type = w.get('typ', 'sluzbowy') # "sluzbowy" lub "prywatny"
                allday = 1 if w.get('calyDzien', w.get('caly_dzien', False)) else 0
                
                # Unikalny klucz do sprawdzania duplikatów
                raw_str = f"{date}_{title}_{phone}_{desc}_{event_type}"
                

                cur.execute("""
                    SELECT COUNT(*) FROM mobile_calendar 
                    WHERE date = ? AND title = ? AND COALESCE(phone, '') = ? AND description = ?
                """, (date, title, phone, desc))
                
                if cur.fetchone()[0] == 0:
                    cur.execute("""
                        INSERT INTO mobile_calendar (date, title, phone, description, raw_data, allday, typ)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    """, (date, title, phone, desc, raw_str, allday, event_type))
                    imported_count += 1
                    
        return imported_count
        
    def get_mobile_calendar_for_date(self, date_str):
        """Pobiera zdarzenia z mobilnego kalendarza dla konkretnego dnia."""
        with self.get_cursor() as cur:
            cur.execute("""
                SELECT title, phone, description, id, typ, raw_data
                FROM mobile_calendar
                WHERE date = ?
                ORDER BY id ASC
            """, (date_str,))
            results = []
            for row in cur.fetchall():
                typ = row[4]
                # Fallback TYLKO dla wpisów sprzed migracji (typ pusty/null)
                if not typ:
                    raw_lower = (row[5] or "").lower()
                    typ = "prywatny" if "prywatny" in raw_lower else "sluzbowy"
                results.append((row[0], row[1], row[2], row[3], typ))
            return results

    def get_mobile_event_types_by_date(self):
        """Zwraca słownik dat i typów zdarzeń dla kolorowych kropek w kalendarzu."""
        events_dict = {}
        with self.get_cursor() as cur:
            cur.execute("SELECT date, raw_data, typ FROM mobile_calendar")
            for date_str, raw_data, typ in cur.fetchall():
                if not date_str:
                    continue
                if date_str not in events_dict:
                    events_dict[date_str] = set()

                if typ:
                    events_dict[date_str].add(typ)
                else:
                    # Fallback dla wpisów sprzed migracji
                    data_lower = (raw_data or "").lower()
                    events_dict[date_str].add("prywatny" if "prywatny" in data_lower else "sluzbowy")
        return events_dict
        
    def get_mobile_allday_events_by_date(self):
        """Zwraca słownik dni ze zdarzeniami całodniowymi pod kolorowe tło."""
        allday_dict = {}
        with self.get_cursor() as cur:
            cur.execute("SELECT date, raw_data, allday FROM mobile_calendar WHERE allday = 1")
            for date_str, raw_data, _ in cur.fetchall():
                if not date_str:
                    continue
                if date_str not in allday_dict:
                    allday_dict[date_str] = set()
                data_lower = (raw_data or "").lower()
                
                if "_prywatny" in data_lower:
                    allday_dict[date_str].add("prywatny")
                else:
                    allday_dict[date_str].add("sluzbowy")
                    
        return allday_dict
        
    def search_mobile_calendar(self, query):
        """Wyszukuje wpisy w kalendarzu mobilnym po tytule, telefonie lub opisie."""
        with self.get_cursor() as cur:
            like_q = f"%{query}%"
            cur.execute("""
                SELECT title, phone, description, id, typ, date 
                FROM mobile_calendar 
                WHERE title LIKE ? OR description LIKE ? OR phone LIKE ?
                ORDER BY date DESC
            """, (like_q, like_q, like_q))
            
            results = []
            for row in cur.fetchall():
                typ = row[4]
                if not typ:
                    typ = "sluzbowy"
                # Zwracamy krotkę zgodną z obsługą w search_entries w widoku:
                # (title, phone, description, id, typ, date)
                results.append((row[0], row[1], row[2], row[3], typ, row[5]))
            return results

_db_instance = None

def get_database(db_path=None, password=None):
    global _db_instance
    if _db_instance is None:
        if db_path is None:
            db_path = get_db_path()
        _db_instance = DatabaseManager(db_path=db_path, password=password)
    return _db_instance
