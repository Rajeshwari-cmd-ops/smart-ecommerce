from werkzeug.security import generate_password_hash
from models.db import get_db_connection

def sync_admin():
    email = "admin@gmail.com"
    password = "admin123" # <--- This will be your password
    
    # This uses your current Flask environment's hashing method
    new_hash = generate_password_hash(password)
    
    print(f"Syncing {email}...")
    print(f"New Hash Generated: {new_hash}")

    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        # Update the existing record with the fresh hash
        cursor.execute(
            "UPDATE users SET password = %s WHERE email = %s",
            (new_hash, email)
        )
        conn.commit()
        if cursor.rowcount > 0:
            print("✅ SUCCESS! Database updated with the correct hash.")
        else:
            print("❌ ERROR: User not found in database.")
    except Exception as e:
        print(f"❌ DATABASE ERROR: {e}")
    finally:
        cursor.close()
        conn.close()

if __name__ == "__main__":
    sync_admin()