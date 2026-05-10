from models.db import get_db_connection
import mysql.connector

def get_all_products():
    conn = get_db_connection()
    if not conn:
        return [] # Safe fallback if database is down
    
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM products")
        return cursor.fetchall()
    except mysql.connector.Error as err:
        print(f"Database error: {err}")
        return []
    finally:
        # This ALWAYS runs, ensuring the connection goes back to the pool
        cursor.close()
        conn.close()


def add_product(name, price, stock, category_id, description):
    conn = get_db_connection()
    if not conn: return False

    try:
        cursor = conn.cursor()
        query = """
            INSERT INTO products (name, price, stock, category_id, description)
            VALUES (%s, %s, %s, %s, %s)
        """
        cursor.execute(query, (name, price, stock, category_id, description))
        conn.commit()
        return True
    except mysql.connector.Error as err:
        print(f"Error adding product: {err}")
        conn.rollback() # Revert any partial changes on error
        return False
    finally:
        cursor.close()
        conn.close()


def reduce_stock(product_id, quantity):
    conn = get_db_connection()
    if not conn: return False

    try:
        cursor = conn.cursor()
        
        # ATOMIC UPDATE: Check stock AND update in one single query
        query = """
            UPDATE products 
            SET stock = stock - %s 
            WHERE id = %s AND stock >= %s
        """
        cursor.execute(query, (quantity, product_id, quantity))
        conn.commit()
        
        # cursor.rowcount tells us how many rows were actually changed
        # If it's 0, it means either the product ID didn't exist, OR the stock was < quantity
        if cursor.rowcount > 0:
            return True
        else:
            return False 

    except mysql.connector.Error as err:
        print(f"Error reducing stock: {err}")
        conn.rollback()
        return False
    finally:
        cursor.close()
        conn.close()