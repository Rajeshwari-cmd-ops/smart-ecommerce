from datetime import datetime
from flask import Blueprint, render_template, session, redirect, request, flash, url_for
from models.db import get_db_connection
from services.analytics_service import AnalyticsService
from services.inventory_service import InventoryService
user_bp = Blueprint("user", __name__)

# ---------------------------------
# SHOP PAGE (HOME)
# ---------------------------------
@user_bp.route("/")
def shop():
    conn = get_db_connection()
    if not conn:
        return "Database Error", 500

    cursor = conn.cursor(dictionary=True)

    # 1. ALWAYS fetch categories first (Fixes the undefined error)
    cursor.execute("SELECT * FROM categories")
    categories = cursor.fetchall()

    # 2. Get Search and Filter inputs
    category_id = request.args.get("category")
    search_query = request.args.get("q")

    # 3. Fetch Products based on user action
    if search_query:
        # Search across name and description
        query = "SELECT * FROM products WHERE name LIKE %s OR description LIKE %s"
        cursor.execute(query, (f"%{search_query}%", f"%{search_query}%"))
    elif category_id:
        # Filter by category sidebar
        cursor.execute("SELECT * FROM products WHERE category_id = %s", (category_id,))
    else:
        # Default view
        cursor.execute("SELECT * FROM products")

    products = cursor.fetchall()


    # 4. Apply Dynamic Pricing Algorithm
    for product in products:
        # Pass the price and stock to our service engine
        new_price, badge_text = InventoryService.get_dynamic_price(product["price"], product["stock"])
        
        product["original_price"] = float(product["price"])
        product["current_price"] = new_price
        product["badge"] = badge_text
        
        # Set colors based on the badge text returned by the service
        if badge_text == "🔥 High Demand":
            product["badge_color"] = "bg-danger"
        elif badge_text == "📉 Clearance Sale":
            product["badge_color"] = "bg-success"
        else:
            product["badge_color"] = ""
            # --- NEW: FETCH RECENTLY VIEWED PRODUCTS ---
    recent_products = []
    if 'recently_viewed' in session and len(session['recently_viewed']) > 0:
        recent_ids = session['recently_viewed']
        
        # Create a dynamic SQL string like: SELECT * FROM products WHERE id IN (%s, %s, %s)
        format_strings = ','.join(['%s'] * len(recent_ids))
        query = f"SELECT * FROM products WHERE id IN ({format_strings})"
        
        cursor.execute(query, tuple(recent_ids))
        # We fetch them, then sort them in Python so they match the order the user clicked them
        fetched_items = {item['id']: item for item in cursor.fetchall()}
        recent_products = [fetched_items[id] for id in recent_ids if id in fetched_items]

    cursor.close()
    conn.close()


    # 5. Pass everything to the template
    # 5. Pass everything to the template
    return render_template(
        "user/shop.html",
        products=products,
        categories=categories,          # From your earlier code
        active_category=category_id,    # From your earlier code
        recent_products=recent_products # <--- ADD THIS LINE HERE!
    )
    
    

    
    # ... (Keep your existing Categories and Dynamic Pricing code here) ...

    # ==========================================
    # DYNAMIC PRICING ENGINE
    # ==========================================
    #for product in products:
       

# ---------------------------------
# ADD TO CART
# ---------------------------------
@user_bp.route("/add-to-cart/<int:product_id>")
def add_to_cart(product_id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM products WHERE id = %s", (product_id,))
    product = cursor.fetchone()
    cursor.close()
    conn.close()

    if not product:
        flash("Product not found.", "error")
        return redirect("/")

    if product['stock'] < 1:
        flash("Sorry, this item is out of stock.", "error")
        return redirect("/")

    # ALGORITHMIC PRICING SYNC
    base_price = float(product['price'])
    calculated_price = base_price

    if 0 < product['stock'] < 5:
        calculated_price = round(base_price * 1.10, 2)  
    elif product['stock'] > 40:
        calculated_price = round(base_price * 0.85, 2) 

    if 'cart' not in session:
        session['cart'] = {}

    product_id_str = str(product_id)

    if product_id_str in session['cart']:
        if session['cart'][product_id_str]['quantity'] < product['stock']:
            session['cart'][product_id_str]['quantity'] += 1
            flash(f"Added another {product['name']} to your cart.", "success")
        else:
            flash(f"Cannot add more. Only {product['stock']} left in stock!", "error")
    else:
        session['cart'][product_id_str] = {
            'name': product['name'],
            'price': calculated_price,  
            'image': product['image'],
            'quantity': 1
        }
        flash(f"{product['name']} added to cart!", "success")

    session.modified = True
    return redirect(request.referrer or "/")

# ---------------------------------
# VIEW CART
# ---------------------------------
@user_bp.route("/cart")
def view_cart():
    cart = session.get("cart", {})
    total_amount = 0

    # Calculate total purely from the session data to preserve dynamic pricing
    for item_id, item_data in cart.items():
        total_amount += (item_data['price'] * item_data['quantity'])

    return render_template("user/cart.html", cart=cart, total_amount=total_amount)

# ---------------------------------
# REMOVE FROM CART
# ---------------------------------
@user_bp.route("/remove-from-cart/<string:product_id>")
def remove_from_cart(product_id):
    cart = session.get("cart", {})
    if product_id in cart:
        product_name = cart[product_id]['name']
        del cart[product_id]
        session['cart'] = cart
        session.modified = True
        flash(f"Removed {product_name} from your cart.", "success")
    return redirect("/cart")

# ---------------------------------
# PLACE ORDER (With Atomic Transactions)
# ---------------------------------
# ---------------------------------
# PLACE ORDER (With Automated Fraud Detection)
# ---------------------------------
# ---------------------------------
# PLACE ORDER (Combined & Fixed)
# ---------------------------------
@user_bp.route("/place-order", methods=["POST"])
def place_order():
    if "user_id" not in session:
        flash("Please log in to place an order.", "error")
        return redirect("/login")

    user_id = session["user_id"]
    cart = session.get("cart")
    
    if not cart:
        flash("Your cart is empty.", "error")
        return redirect("/cart")

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    try:
        total_amount = 0
        risk_score = 0 

        # 1. Verify stock and calculate total
        for product_id, item_data in cart.items():
            qty = item_data['quantity']
            cursor.execute("SELECT stock, name FROM products WHERE id=%s", (product_id,))
            db_product = cursor.fetchone()

            if not db_product or db_product['stock'] < qty:
                flash(f"Sorry, {item_data['name']} does not have enough stock.", "error")
                return redirect("/cart")
                
            total_amount += float(item_data['price']) * qty
            
            # FRAUD RULE 1: Bulk buying high-ticket items
            if float(item_data['price']) > 10000 and qty >= 3:
                risk_score += 30 

        # FRAUD RULE 2: High cart value
        if total_amount > 75000:
            risk_score += 40

        # FRAUD RULE 3: Suspicious time (FIXED DATETIME CALL)
        # Since we did 'from datetime import datetime', we just use datetime.now()
        current_hour = datetime.now().hour
        if 1 <= current_hour <= 5:
            risk_score += 20

        # Final Status Decision
        order_status = "Pending"
        if risk_score >= 50:
            order_status = "Quarantined - High Risk"

        # 2. Create the Order Record (Let MySQL handle the date with NOW())
        cursor.execute("""
            INSERT INTO orders (user_id, total_amount, status, risk_score, order_date) 
            VALUES (%s, %s, %s, %s, NOW())
        """, (user_id, total_amount, order_status, risk_score))
        
        order_id = cursor.lastrowid

        # 3. Create Order Items and Deduct Stock
        for product_id, item_data in cart.items():
            cursor.execute("""
                INSERT INTO order_items (order_id, product_id, quantity, price) 
                VALUES (%s, %s, %s, %s)
            """, (order_id, product_id, item_data['quantity'], item_data['price']))

            cursor.execute(
                "UPDATE products SET stock = stock - %s WHERE id=%s",
                (item_data['quantity'], product_id)
            )

        conn.commit()
        session.pop("cart", None) 
        
        if risk_score >= 50:
            flash("Order flagged for security review.", "warning")
        else:
            flash("Order placed successfully!", "success")
            
        return render_template("user/order_success.html", order_id=order_id)

    except Exception as e:
        conn.rollback() 
        print(f"Checkout Error: {e}")
        flash("An error occurred during checkout.", "error")
        return redirect("/cart")
    finally:
        cursor.close()
        conn.close()
# ---------------------------------
# PRODUCT DETAILS
# ---------------------------------
@user_bp.route("/product/<int:product_id>")
def product_details(product_id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM products WHERE id=%s", (product_id,))
    product = cursor.fetchone()
    # --- NEW: RECENTLY VIEWED TRACKER LOGIC ---
    if product:
        # Initialize the list if it doesn't exist
        if 'recently_viewed' not in session:
            session['recently_viewed'] = []
            
        # If the product is already in the list, remove it so we can put it at the front
        if id in session['recently_viewed']:
            session['recently_viewed'].remove(id)
            
        # Insert the current product ID at the very beginning of the list
        session['recently_viewed'].insert(0, id)
        
        # Keep only the last 4 items to prevent the cookie from getting too large
        session['recently_viewed'] = session['recently_viewed'][:4]
        session.modified = True # Tell Flask to save the cookie
    # ------------------------------------------
    cursor.close()
    conn.close()

    if not product:
        return "Product not found", 404

    # Apply algorithmic pricing to the details page too!
    product["original_price"] = float(product["price"])
    product["current_price"] = float(product["price"])
    
    if 0 < product["stock"] < 5:
        product["current_price"] = round(product["original_price"] * 1.10, 2)
    elif product["stock"] > 40:
        product["current_price"] = round(product["original_price"] * 0.85, 2)

    return render_template("user/product_details.html", product=product)

# ---------------------------------
# MY ORDERS
# ---------------------------------
@user_bp.route("/my-orders")
def my_orders():
    if "user_id" not in session:
        return redirect("/login")

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("""
        SELECT id, total_amount, status, order_date
        FROM orders
        WHERE user_id=%s
        ORDER BY order_date DESC
    """, (session["user_id"],))

    orders = cursor.fetchall()
    cursor.close()
    conn.close()

    return render_template("user/my_orders.html", orders=orders)
# ---------------------------------
# SMART BUDGET AUTO-CART (Greedy Algorithm)
# ---------------------------------
@user_bp.route("/smart-budget", methods=["GET", "POST"])
def smart_budget():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    if request.method == "POST":
        budget = float(request.form.get("budget"))
        target_category = request.form.get("category_id")

        # Fetch products, filtering by category if requested
        if target_category:
            cursor.execute("SELECT * FROM products WHERE stock > 0 AND category_id = %s ORDER BY price DESC", (target_category,))
        else:
            cursor.execute("SELECT * FROM products WHERE stock > 0 ORDER BY price DESC")
            
        available_products = cursor.fetchall()

        if 'cart' not in session:
            session['cart'] = {}

        remaining_budget = budget
        items_added = 0

        # THE GREEDY ALGORITHM
        for product in available_products:
            # Check if we can afford it and it's not already maxed out in the cart
            product_id_str = str(product['id'])
            current_qty_in_cart = session['cart'].get(product_id_str, {}).get('quantity', 0)

            if product['price'] <= remaining_budget and current_qty_in_cart < product['stock']:
                # Add to cart
                if product_id_str in session['cart']:
                    session['cart'][product_id_str]['quantity'] += 1
                else:
                    session['cart'][product_id_str] = {
                        'name': product['name'],
                        'price': float(product['price']),
                        'image': product['image'],
                        'quantity': 1
                    }
                
                # Deduct from budget
                remaining_budget -= float(product['price'])
                items_added += 1

        session.modified = True
        
        if items_added > 0:
            flash(f"Magic! We built a cart for you. You have ₹{remaining_budget:.2f} left over.", "success")
            return redirect("/cart")
        else:
            flash("Your budget was too low to buy any items in this category.", "error")

    # For the GET request, just fetch categories for the dropdown menu
    cursor.execute("SELECT * FROM categories")
    categories = cursor.fetchall()
    cursor.close()
    conn.close()

    return render_template("user/smart_budget.html", categories=categories)
@user_bp.route("/profile")
def profile():
    if "user_id" not in session:
        return redirect("/login")

    user_id = session["user_id"]
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    # 1. Basic User Info
    cursor.execute("SELECT name, email, role FROM users WHERE id = %s", (user_id,))
    user_info = cursor.fetchone()

    # 2. ANALYTICS: Total Spent & Total Orders
    cursor.execute("""
        SELECT COUNT(id) as total_orders, SUM(total_amount) as total_spent 
        FROM orders WHERE user_id = %s AND status != 'Cancelled'
    """, (user_id,))
    stats = cursor.fetchone()

    # 3. ANALYTICS: Most Purchased Category (The "Favorite" Category)
    cursor.execute("""
        SELECT c.name, COUNT(oi.id) as item_count
        FROM order_items oi
        JOIN products p ON oi.product_id = p.id
        JOIN categories c ON p.category_id = c.id
        JOIN orders o ON oi.order_id = o.id
        WHERE o.user_id = %s
        GROUP BY c.name
        ORDER BY item_count DESC LIMIT 1
    """, (user_id,))
    fav_category = cursor.fetchone()

    # 4. RECENT ORDERS
    cursor.execute("SELECT * FROM orders WHERE user_id = %s ORDER BY order_date DESC LIMIT 5", (user_id,))
    recent_orders = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template("user/profile.html", 
                           user=user_info, 
                           stats=stats, 
                           fav_category=fav_category, 
                           orders=recent_orders)
@user_bp.route("/checkout", methods=["POST"])
def checkout():
    if "user_id" not in session:
        return redirect("/login")

    user_id = session["user_id"]
    cart = session.get("cart", {})
    
    if not cart:
        flash("Your cart is empty!", "error")
        return redirect("/cart")

    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        # 1. Calculate Total
        total_price = sum(float(item['price']) * item['quantity'] for item in cart.values())
        
        # 2. Fraud Detection (Risk Score)
        risk_score = 0
        if total_price > 50000: risk_score += 30 # High value order
        
        # 3. Create Order
        cursor.execute("""
            INSERT INTO orders (user_id, total_amount, status, risk_score) 
            VALUES (%s, %s, %s, %s)
        """, (user_id, total_price, 'Pending', risk_score))
        
        order_id = cursor.lastrowid

        # 4. Insert Items
        for product_id, item in cart.items():
            cursor.execute("""
                INSERT INTO order_items (order_id, product_id, quantity, price) 
                VALUES (%s, %s, %s, %s)
            """, (order_id, product_id, item['quantity'], item['price']))

        conn.commit()
        session.pop("cart", None) # Clear the cart
        flash("Order placed successfully!", "success")
        return redirect("/profile")

    except Exception as e:
        conn.rollback()
        print(f"Checkout Error: {e}")
        flash("An error occurred during checkout. Please try again.", "error")
        return redirect("/cart")
    finally:
        cursor.close()
        conn.close()