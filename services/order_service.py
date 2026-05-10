from models.db import get_db_connection
import mysql.connector

def create_order(user_id, cart):
    conn = get_db_connection()
    if not conn:
        return None

    try:
        # 1. Start a strict transaction on this specific connection
        conn.start_transaction()
        cursor = conn.cursor(dictionary=True)

        # 2. Fetch all product prices and stock in ONE single query
        product_ids = tuple(cart.keys())
        format_strings = ','.join(['%s'] * len(product_ids))
        cursor.execute(f"SELECT id, price, stock FROM products WHERE id IN ({format_strings})", product_ids)
        
        products = cursor.fetchall()
        product_data = {str(p["id"]): p for p in products}

        total_amount = 0

        # 3. Pre-check stock and calculate total before changing anything
        for p_id, qty in cart.items():
            if p_id not in product_data or product_data[p_id]["stock"] < qty:
                # If stock is too low, raise an error to trigger the rollback
                raise ValueError(f"Insufficient stock for product ID {p_id}")
            total_amount += product_data[p_id]["price"] * qty

        # 4. Create the main order
        cursor.execute(
            "INSERT INTO orders (user_id, total_amount, status) VALUES (%s, %s, 'Pending')",
            (user_id, total_amount)
        )
        order_id = cursor.lastrowid

        # 5. Create order items AND reduce stock natively inside THIS transaction
        for p_id, qty in cart.items():
            price = product_data[p_id]["price"]
            
            cursor.execute(
                """
                INSERT INTO order_items (order_id, product_id, quantity, price)
                VALUES (%s, %s, %s, %s)
                """,
                (order_id, p_id, qty, price)
            )
            
            # Update the stock directly using the shared cursor
            cursor.execute(
                "UPDATE products SET stock = stock - %s WHERE id=%s",
                (qty, p_id)
            )

        # 6. If we reach this line, everything worked! Save it all permanently.
        conn.commit()
        return order_id

    except (mysql.connector.Error, ValueError) as err:
        # If ANYTHING goes wrong (like low stock or a lost connection), undo everything.
        print(f"Transaction failed: {err}")
        conn.rollback() 
        return None

    finally:
        # Always return the connection to the pool
        cursor.close()
        conn.close()