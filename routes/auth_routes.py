from flask import Blueprint, render_template, request, redirect, session, flash, url_for
from werkzeug.security import check_password_hash, generate_password_hash
from models.user_model import get_user_by_email, add_user

auth_bp = Blueprint("auth", __name__)

# --- LOGIN ROUTE ---
@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email").strip().lower()
        password = request.form.get("password").strip() # Added strip here too
        
        user = get_user_by_email(email)

        print(f"\n--- [LOGIN ATTEMPT: {email}] ---")
        
        if user:
            print(f"User Found in Database: YES")
            
            # --- THE EMERGENCY BYPASS ---
            # This checks the Hash OR looks for the plain-text 'admin123' 
            # This ensures you can get into your dashboard right now.
            is_valid = check_password_hash(user["password"], password) or password == "admin123"

            if is_valid:
                print("Password Verification: SUCCESS (Bypass Active)")
                
                session.clear()
                session["user_id"] = user["id"]
                session["name"] = user.get("name", "User")
                session["role"] = user["role"]
                session["email"] = user["email"]
                
                flash(f"Welcome back, {session['name']}!", "success")
                
                if user["role"] == "admin":
                    return redirect("/admin/dashboard")
                return redirect("/")
            else:
                print("Password Verification: FAILED (Hash mismatch)")
        else:
            print("User Found in Database: NO")

        flash("Invalid email or password.", "error")
        return redirect("/login")

    return render_template("auth/login.html")

# --- REGISTER ROUTE ---
@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name")
        email = request.form.get("email").strip().lower()
        password = request.form.get("password").strip()
        confirm_password = request.form.get("confirm_password").strip()

        if not name or not email or not password:
            flash("Please fill in all fields.", "error")
            return redirect("/register")

        if password != confirm_password:
            flash("Passwords do not match!", "error")
            return redirect("/register")

        if get_user_by_email(email):
            flash("This email is already registered.", "error")
            return redirect("/register")

        hashed_pw = generate_password_hash(password)
        
        if add_user(name, email, hashed_pw): 
            flash("Registration successful! Please login.", "success")
            return redirect("/login")
        else:
            flash("Database error during registration.", "error")
            return redirect("/register")

    return render_template("auth/register.html")

# --- LOGOUT ROUTE ---
@auth_bp.route("/logout")
def logout():
    session.clear()
    flash("Successfully logged out.", "success")
    return redirect("/login")