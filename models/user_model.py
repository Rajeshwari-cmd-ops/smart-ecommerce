from models.db import get_db_connection

def get_user_by_email(email):
    conn = get_db_connection()
    if not conn:
        print("DEBUG: Failed to get connection from pool")
        return None
    
    # dictionary=True is MANDATORY for our login logic
    cursor = conn.cursor(dictionary=True)
    
    try:
        query = "SELECT * FROM users WHERE email = %s"
        cursor.execute(query, (email,))
        user = cursor.fetchone()
        
        if user:
            print(f"DEBUG: Found user {user['email']} with role {user['role']}")
        else:
            print(f"DEBUG: No user found with email {email}")
            
        return user
    except Exception as e:
        print(f"DEBUG: Database Error - {e}")
        return None
    finally:
        cursor.close()
        conn.close() # Returns connection to the pool

def add_user(name, email, hashed_password, role='user'):
    """
    Inserts a new user into the database securely.
    Defaults to 'user' role unless specified.
    """
    conn = get_db_connection()
    if not conn:
        print("Error: Could not connect to the database.")
        return False
        
    try:
        cursor = conn.cursor()
        
        # 🚨 THE FIX: 'name' is now in the query, and there are FOUR %s placeholders!
        query = "INSERT INTO users (name, email, password, role) VALUES (%s, %s, %s, %s)"
        
        # 🚨 THE FIX: 'name' is now passed into the execute tuple!
        cursor.execute(query, (name, email, hashed_password, role))
        
        conn.commit() # This officially saves the data to MySQL
        return True
        
    except Exception as e:
        # We turned off the nuclear option. It will now fail safely and print the error here.
        print(f"Database error during registration: {e}")
        return False 
        
    finally:
        cursor.close()
        conn.close()