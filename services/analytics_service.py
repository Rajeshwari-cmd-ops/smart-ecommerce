from datetime import datetime

class AnalyticsService:
    @staticmethod
    def calculate_fraud_risk(user_id, total_amount, cart_items):
        """Returns a risk score from 0-100 based on behavioral patterns."""
        risk_score = 0
        
        # Rule 1: High Value Transaction
        if total_amount > 50000:
            risk_score += 30
            
        # Rule 2: Suspicious Time (Late night orders)
        current_hour = datetime.now().hour
        if 1 <= current_hour <= 5:
            risk_score += 25
            
        # Rule 3: Bulk buying high-ticket items
        for item in cart_items.values():
            if float(item['price']) > 15000 and item['quantity'] >= 3:
                risk_score += 40
                
        return min(risk_score, 100)

    @staticmethod
    def get_sales_growth(current_sales, previous_sales):
        """Calculates percentage growth between two periods."""
        if previous_sales == 0:
            return 100.0
        return round(((current_sales - previous_sales) / previous_sales) * 100, 2)