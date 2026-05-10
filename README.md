# 🛍️ Smart-Commerce: Next-Gen E-Commerce Platform

A feature-rich e-commerce application built with **Flask** and **MySQL**, featuring advanced business intelligence and security algorithms.

## ✨ Advanced Features
- **Dynamic Pricing Engine:** Prices adjust automatically based on stock velocity (Scarcity pricing).
- **Fraud Detection System:** Orders are analyzed and "Quarantined" based on a risk-scoring algorithm.
- **Predictive Inventory:** Admin dashboard predicts "Days until out of stock" using sales data.
- **Smart Budget Cart:** A greedy algorithm that fills a user's cart based on a specified budget.

## 🛠️ Tech Stack
- **Backend:** Python (Flask)
- **Database:** MySQL
- **Frontend:** Bootstrap 5, Chart.js
- **Auth:** Werkzeug Security Hashing

## 🚀 Quick Start
1. Clone the repo.
2. Install requirements: `pip install -r requirements.txt`
3. Seed the database: `python scripts/seed_db.py`
4. Run the app: `python app.py`