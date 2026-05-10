import mysql.connector
from werkzeug.security import generate_password_hash

# Database Configuration
db_config = {
    'host': 'localhost',
    'user': 'root',
    'password': 'your_password', # Change this!
    'database': 'your_db_name'   # Change this!
}

def seed_database():
    try:
        conn = mysql.connector.connect(**db_config)
        cursor = conn.cursor()

        print("--- 🗑️ Cleaning existing data ---")
        cursor.execute("SET FOREIGN_KEY_CHECKS = 0")
        cursor.execute("TRUNCATE TABLE order_items")
        cursor.execute("TRUNCATE TABLE orders")
        cursor.execute("TRUNCATE TABLE products")
        cursor.execute("TRUNCATE TABLE users")
        cursor.execute("SET FOREIGN_KEY_CHECKS = 1")

        print("--- 👤 Creating Admin and Users ---")
        users = [
            ('Admin User', 'admin@gmail.com', generate_password_hash('admin123'), 'admin'),
            ('Rahul Sharma', 'rahul@gmail.com', generate_password_hash('user123'), 'user'),
            ('Anjali Gupta', 'anjali@gmail.com', generate_password_hash('user123'), 'user')
        ]
        cursor.executemany("INSERT INTO users (name, email, password, role) VALUES (%s, %s, %s, %s)", users)

        print("--- 📦 Adding Diverse Products ---")
        products = [
            # Electronics
            ('Gaming Laptop', 'High-end gaming laptop with RTX 4060', 85000.00, 10, 'Electronics', 'TechNova', 16, 512),
            ('Noise-Canceling Headphones', 'Wireless over-ear headphones', 12000.00, 25, 'Electronics', 'AudioPure', 0, 0),
            
            # Fashion
            ('Oversized Cotton Hoodie', '100% organic cotton, unisex fit', 1999.00, 45, 'Fashion', 'UrbanStyle', 0, 0),
            ('Classic White Sneakers', 'Minimalist leather sneakers', 3499.00, 30, 'Fashion', 'StepUp', 0, 0),
            
            # Fitness
            ('Adjustable Dumbbell Set', 'Dumbbells ranging from 2kg to 20kg', 5500.00, 15, 'Fitness', 'IronGrip', 0, 0),
            ('Yoga Mat Pro', 'Extra thick, non-slip rubber mat', 1200.00, 60, 'Fitness', 'ZenFlow', 0, 0),
            
            # Beauty
            ('Vitamin C Serum', 'Brightening facial serum for glowing skin', 899.00, 100, 'Beauty', 'GlowLab', 0, 0),
            ('Matte Lipstick Set', 'Long-lasting colors, pack of 5', 1499.00, 80, 'Beauty', 'VelvetTouch', 0, 0),
            
            # Home & Decor
            ('RGB LED Strip Lights', '5-meter Bluetooth controlled lights', 799.00, 3, 'Home & Decor', 'BrightLife', 0, 0) # Low stock for testing!
        ]
        
        # Note: Ensure your 'products' table has 'category', 'brand', 'ram_gb', and 'storage_gb' columns
        query = """INSERT INTO products (name, description, price, stock, category, brand, ram_gb, storage_gb) 
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s)"""
        cursor.executemany(query, products)

        conn.commit()
        print("✅ SUCCESS: Database seeded with 3 users and 9 diverse products!")

    except Exception as e:
        print(f"❌ ERROR: {e}")
    finally:
        cursor.close()
        conn.close()

if __name__ == "__main__":
    seed_database()