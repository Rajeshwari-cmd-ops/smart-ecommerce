from flask import Blueprint, jsonify, request
from models.db import get_db_connection
import mysql.connector

api_bp = Blueprint("api", __name__)

# GET ALL PRODUCTS (With Pagination)
@api_bp.route("/api/products", methods=["GET"])
def get_products():
    # Get page and limit from URL parameters (e.g., /api/products?page=1&limit=10)
    page = request.args.get('page', 1, type=int)
    limit = request.args.get('limit', 10, type=int)
    offset = (page - 1) * limit

    conn = get_db_connection()
    if not conn:
        return jsonify({"error": "Database connection failed"}), 500

    try:
        cursor = conn.cursor(dictionary=True)
        # Fetch only the products for the current page
        cursor.execute("SELECT * FROM products LIMIT %s OFFSET %s", (limit, offset))
        products = cursor.fetchall()
        
        return jsonify({
            "page": page,
            "limit": limit,
            "count": len(products),
            "data": products
        }), 200

    except mysql.connector.Error as err:
        return jsonify({"error": str(err)}), 500
    finally:
        cursor.close()
        conn.close()


# GET SINGLE PRODUCT (With 404 Handling)
@api_bp.route("/api/product/<int:id>", methods=["GET"])
def get_product(id):
    conn = get_db_connection()
    if not conn:
        return jsonify({"error": "Database connection failed"}), 500

    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM products WHERE id=%s", (id,))
        product = cursor.fetchone()

        if product:
            return jsonify(product), 200
        else:
            # Explicitly return a 404 if the product doesn't exist
            return jsonify({"error": "Product not found"}), 404

    except mysql.connector.Error as err:
        return jsonify({"error": str(err)}), 500
    finally:
        cursor.close()
        conn.close()