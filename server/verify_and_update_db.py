import sqlite3
import os

DB_PATH = "vantage.db"

def verify_and_update_db():
    if not os.path.exists(DB_PATH):
        print(f"Database {DB_PATH} not found.")
        return

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # Check existing columns
    cursor.execute("PRAGMA table_info(users)")
    columns = [info[1] for info in cursor.fetchall()]
    
    print(f"Existing columns in 'users': {columns}")

    # Add is_2fa_enabled if missing
    if "is_2fa_enabled" not in columns:
        print("Adding column 'is_2fa_enabled'...")
        try:
            cursor.execute("ALTER TABLE users ADD COLUMN is_2fa_enabled BOOLEAN DEFAULT 0")
            conn.commit()
            print("Successfully added 'is_2fa_enabled'.")
        except Exception as e:
            print(f"Error adding 'is_2fa_enabled': {e}")
    else:
        print("'is_2fa_enabled' already exists.")

    # Add two_factor_secret if missing
    if "two_factor_secret" not in columns:
        print("Adding column 'two_factor_secret'...")
        try:
            cursor.execute("ALTER TABLE users ADD COLUMN two_factor_secret TEXT DEFAULT NULL")
            conn.commit()
            print("Successfully added 'two_factor_secret'.")
        except Exception as e:
            print(f"Error adding 'two_factor_secret': {e}")
    else:
        print("'two_factor_secret' already exists.")

    conn.close()

if __name__ == "__main__":
    verify_and_update_db()