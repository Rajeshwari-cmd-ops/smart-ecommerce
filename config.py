import os
from dotenv import load_dotenv

# This loads the hidden variables from your .env file into Python
load_dotenv() 

class Config:
    # os.environ.get("KEY", "fallback_value") grabs the secret securely
    SECRET_KEY = os.environ.get("SECRET_KEY", "fallback_dev_key")

    DB_CONFIG = {
        "host": os.environ.get("DB_HOST", "localhost"),
        "user": os.environ.get("DB_USER", "root"),
        "password": os.environ.get("DB_PASSWORD", "Uma098123#"),
        "database": os.environ.get("DB_NAME", "smart_ecommerce")
    }