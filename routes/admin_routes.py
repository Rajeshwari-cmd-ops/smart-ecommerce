import csv
from flask import Response
from models.db import get_db_connection
from flask import Blueprint, render_template, request, redirect, session, current_app
import os
from io import StringIO
from werkzeug.utils import secure_filename
from services.analytics_service import AnalyticsService
from services.inventory_service import InventoryService
admin_bp = Blueprint("admin", __name__)

# -----------------------------
# UPLOAD FOLDER
# -----------------------------
UPLOAD_FOLDER = "static/uploads"

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)


# -----------------------------
# ADMIN DASHBOARD
# -----------------------------
# ... (Keep your imports at the top)


@admin_bp.route("/dashboard")
def dashboard():
    if "role" not in session or session["role"] != "admin":
        return redirect("/login")

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    try:
        # 1. Standard Metrics
        cursor.execute("SELECT COUNT(*) AS total_orders FROM orders")
        total_orders = cursor.fetchone()["total_orders"]

        cursor.execute("SELECT IFNULL(SUM(total_amount),0) AS total_sales FROM orders")
        total_sales = cursor.fetchone()["total_sales"]
        # --- NEW: USE THE ANALYTICS SERVICE HERE ---
        # Fetch current month and previous month sales
        cursor.execute("""
            SELECT 
                SUM(CASE WHEN MONTH(order_date) = MONTH(CURRENT_DATE()) THEN total_amount ELSE 0 END) as current_month,
                SUM(CASE WHEN MONTH(order_date) = MONTH(CURRENT_DATE() - INTERVAL 1 MONTH) THEN total_amount ELSE 0 END) as previous_month
            FROM orders
        """)
        growth_data = cursor.fetchone()
        current_sales = float(growth_data['current_month'] or 0)
        previous_sales = float(growth_data['previous_month'] or 0)
        
        # This makes the "not accessed" warning disappear!
        sales_growth_percentage = AnalyticsService.get_sales_growth(current_sales, previous_sales)
        # 2. FEATURE: QUARANTINED ORDERS (Fraud Detection)
        cursor.execute("SELECT COUNT(*) AS flagged_count FROM orders WHERE status LIKE '%Quarantined%'")
        flagged_orders = cursor.fetchone()["flagged_count"]

        # 3. FEATURE: LOW STOCK ALERT
        cursor.execute("SELECT name, stock FROM products WHERE stock < 5")
        low_stock_products = cursor.fetchall()
        low_stock = len(low_stock_products)

        # 4. RECENT ORDERS
        cursor.execute("""
            SELECT o.id, u.email, o.total_amount, o.status, o.risk_score, o.order_date
            FROM orders o
            JOIN users u ON o.user_id = u.id
            ORDER BY o.order_date DESC
            LIMIT 5
        """)
        recent_orders = cursor.fetchall()

        # 5. SALES CHART DATA
        cursor.execute("""
            SELECT DATE(order_date) AS date, SUM(total_amount) AS total
            FROM orders GROUP BY DATE(order_date) ORDER BY DATE(order_date)
        """)
        sales_data = cursor.fetchall()
        chart_labels = [str(row["date"]) for row in sales_data]
        chart_data = [float(row["total"]) for row in sales_data]

        # 6. FEATURE: INVENTORY PREDICTIONS & AI ADVICE (Cleaned up)
        cursor.execute("""
            SELECT p.id, p.name, p.stock, IFNULL(SUM(oi.quantity), 0) as total_sold
            FROM products p
            LEFT JOIN order_items oi ON p.id = oi.product_id
            GROUP BY p.id
        """)
        raw_products = cursor.fetchall()
        
        inventory_predictions = []
        for p in raw_products:
            # 1. Calculate Days Left using Service
            days_left = InventoryService.predict_stockout_days(p['stock'], p['total_sold'])
            
            # 2. Get AI Smart Advice using Service
            advice_text, advice_color = InventoryService.get_ai_restock_advice(p['stock'], p['total_sold'])
            
            inventory_predictions.append({
                'name': p['name'],
                'stock': p['stock'],
                'total_sold': p['total_sold'],
                'days_until_out': days_left,
                'ai_advice': advice_text,    
                'advice_color': advice_color 
            })

        # 7. PIE CHART DATA (Cleaned up)
        cursor.execute("SELECT category, COUNT(*) as count FROM products GROUP BY category")
        cat_data = cursor.fetchall()
        category_labels = [str(row['category']) for row in cat_data] if cat_data else []
        category_counts = [int(row['count']) for row in cat_data] if cat_data else []

    except Exception as e:
        print(f"Dashboard Error: {e}")
        return f"Database Error: {e}", 500
    finally:
        cursor.close()
        conn.close()

    return render_template(
        "admin/dashboard.html",
        total_orders=total_orders,
        total_sales=total_sales,
        sales_growth=sales_growth_percentage,
        low_stock=low_stock,
        flagged_orders=flagged_orders,
        recent_orders=recent_orders,
        chart_labels=chart_labels,
        chart_data=chart_data,
        low_stock_products=low_stock_products,
        inventory_predictions=inventory_predictions,
        category_labels=category_labels, 
        category_counts=category_counts  
    )


# ---------------------------------
# UPDATED EXPORT (Includes Risk Scores)
# ---------------------------------

    
# -----------------------------
# VIEW PRODUCTS
# -----------------------------

# ADD PRODUCT
# -----------------------------
import os
from werkzeug.utils import secure_filename
@admin_bp.route("/add_product", methods=["GET", "POST"])
def add_product():
    if "role" not in session or session["role"] != "admin":
        return redirect("/login")

    if request.method == "POST":
        name = request.form["name"]
        price = request.form["price"]
        stock = request.form["stock"]

        # Safely grab the image
        image = request.files.get("image")
        filename = "default.jpg" 
        if image and image.filename != "":
            # 1. Secure the name
            filename = secure_filename(image.filename)
            
            # 2. Use a simple relative path
            # This looks directly into the folder you just created manually
            image_path = os.path.join('static', 'uploads', filename)
            
            # 3. Save
            try:
                image.save(image_path)
            except Exception as e:
                print(f"Error saving image: {e}")
                # Fallback so it doesn't crash the whole app
                filename = "default.jpg"

        # Save everything to the database
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO products (name, price, stock, image) VALUES (%s,%s,%s,%s)",
            (name, price, stock, filename)
        )
        conn.commit()
        cursor.close()
        conn.close()

        # Redirect to the inventory table on success!
        return redirect("/admin/products")

    # If it's a GET request, just show the HTML form
    return render_template("admin/add_product.html")

@admin_bp.route("/products")
def products():
    if "role" not in session or session["role"] != "admin":
        return redirect("/login")

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    # Fetch all products, newest first
    cursor.execute("SELECT * FROM products ORDER BY id DESC")
    all_products = cursor.fetchall()
    
    cursor.close()
    conn.close()

    return render_template("admin/products.html", products=all_products)
# -----------------------------
# VIEW ORDERS
# -----------------------------
@admin_bp.route("/orders")
def orders():

    if "role" not in session or session["role"] != "admin":
        return redirect("/login")

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("""
        SELECT orders.id,
               users.email,
               orders.total_amount,
               orders.status,
               orders.order_date
        FROM orders
        JOIN users ON orders.user_id = users.id
        ORDER BY orders.order_date DESC
    """)

    orders = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template("admin/orders.html", orders=orders)


# -----------------------------
# UPDATE ORDER STATUS
# -----------------------------
@admin_bp.route("/update-order/<int:order_id>", methods=["POST"])
def update_order(order_id):

    if "role" not in session or session["role"] != "admin":
        return redirect("/login")

    status = request.form.get("status")

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute(
        "UPDATE orders SET status=%s WHERE id=%s",
        (status, order_id)
    )

    conn.commit()

    cursor.close()
    conn.close()

    return redirect("/admin/orders")


# -----------------------------
# DELETE PRODUCT
# -----------------------------

# ---------------------------------
# EXPORT SALES DATA (CSV)
# ---------------------------------
@admin_bp.route("/export_sales")
def export_sales():
    if "role" not in session or session["role"] != "admin":
        return redirect("/login")

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    # Fetching a flat, analytical view of the data
    cursor.execute("""
        SELECT 
            o.id AS Order_ID,
            o.order_date AS Date,
            u.email AS Customer_Email,
            p.category AS Category,
            p.name AS Product,
            oi.quantity AS Quantity_Sold,
            oi.price AS Price_Per_Unit,
            (oi.quantity * oi.price) AS Total_Revenue,
            o.risk_score AS Fraud_Risk_Score
        FROM orders o
        JOIN users u ON o.user_id = u.id
        JOIN order_items oi ON o.id = oi.order_id
        JOIN products p ON oi.product_id = p.id
        ORDER BY o.order_date DESC
    """)
    sales_data = cursor.fetchall()
    cursor.close()
    conn.close()

    # Generate CSV in memory
    def generate():
        data = StringIO()
        writer = csv.writer(data)
        
        # Write Headers
        if sales_data:
            writer.writerow(sales_data[0].keys())
        
        # Write Data
        for row in sales_data:
            writer.writerow(row.values())
            yield data.getvalue()
            data.seek(0)
            data.truncate(0)

    # Send file to browser as a download
    headers = {
        "Content-Disposition": "attachment; filename=smart_ecommerce_sales_data.csv",
        "Content-Type": "text/csv"
    }
    return Response(generate(), headers=headers)
@admin_bp.route("/delete_product/<int:id>")
def delete_product(id):

    if "role" not in session or session["role"] != "admin":
        return redirect("/login")

    conn = get_db_connection()
    cursor = conn.cursor()

    # Delete child records first
    cursor.execute("DELETE FROM order_items WHERE product_id = %s", (id,))

    # Then delete product
    cursor.execute("DELETE FROM products WHERE id = %s", (id,))

    conn.commit()

    cursor.close()
    conn.close()

    return redirect("/admin/products")
@admin_bp.route("/edit_product/<int:id>", methods=["GET", "POST"])
def edit_product(id):
    if "role" not in session or session["role"] != "admin":
        return redirect("/login")
        
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    if request.method == "POST":
        name = request.form["name"]
        price = request.form["price"]
        stock = request.form["stock"]
        
        # Update the product in the database
        cursor.execute("""
            UPDATE products 
            SET name=%s, price=%s, stock=%s 
            WHERE id=%s
        """, (name, price, stock, id))
        
        conn.commit()
        cursor.close()
        conn.close()
        return redirect("/admin/products")

    # This part runs when you first click the "Edit" button
    cursor.execute("SELECT * FROM products WHERE id = %s", (id,))
    product = cursor.fetchone()
    cursor.close()
    conn.close()
    
    if not product:
        return "Product not found", 404
        
    return render_template("admin/edit_product.html", product=product)