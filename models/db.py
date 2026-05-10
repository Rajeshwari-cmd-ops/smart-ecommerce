import mysql.connector
from mysql.connector import pooling
from config import Config

# Initialize the pool globally so it runs when the app starts
try:
    db_pool = mysql.connector.pooling.MySQLConnectionPool(
        pool_name="ecommerce_pool",
        pool_size=5,  # Holds 5 connections ready to go
        pool_reset_session=True,
        **Config.DB_CONFIG
    )
    print("Database connection pool created successfully.")
except mysql.connector.Error as err:
    print(f"Error creating connection pool: {err}")

def get_db_connection():
    """
    Borrows a connection from the pool. 
    Make sure to close the connection in your routes/models so it returns to the pool!
    """
    try:
        return db_pool.get_connection()
    except mysql.connector.Error as err:
        print(f"Error getting connection from pool: {err}")
        return None