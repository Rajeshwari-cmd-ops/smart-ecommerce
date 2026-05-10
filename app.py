from flask import Flask
from config import Config


def create_app():
    app = Flask(__name__)
    app.secret_key = "super_secret_bca_project_key"
    app.config.from_object(Config)

    # LOCAL imports (placed inside the factory to prevent circular dependencies)
    from routes.auth_routes import auth_bp
    from routes.admin_routes import admin_bp
    from routes.user_routes import user_bp
    from routes.api_routes import api_bp

    # Register all Blueprints
    app.register_blueprint(auth_bp)
    
    # Prefixing admin routes keeps the URL structure organized
    app.register_blueprint(admin_bp, url_prefix="/admin")
    
    app.register_blueprint(user_bp)
    
    # FIX: Registered the API blueprint so your endpoints actually work!
    # (Note: Since your api routes already start with '/api/', we don't need a url_prefix here)
    app.register_blueprint(api_bp) 

    return app

# Instantiate the app object here so WSGI production servers (like Gunicorn) can import it
app = create_app()

if __name__ == "__main__":
    # debug=True is fantastic for local development, but ensure this is turned to False in production!
    app.run(debug=True)