class InventoryService:
    @staticmethod
    def get_dynamic_price(base_price, stock):
        """Logic for Scarcity Pricing and Clearance Sales."""
        base_price = float(base_price)
        
        # Scarcity: Stock is low, increase price by 10%
        if 0 < stock < 5:
            return round(base_price * 1.10, 2), "🔥 High Demand"
            
        # Clearance: Stock is too high, decrease price by 15%
        elif stock > 40:
            return round(base_price * 0.85, 2), "📉 Clearance Sale"
            
        return base_price, None

    @staticmethod
    def predict_stockout_days(current_stock, total_sold_30_days):
        """Predicts when a product will hit zero stock."""
        if total_sold_30_days <= 0:
            return "N/A"
            
        daily_velocity = total_sold_30_days / 30
        days_left = current_stock / daily_velocity
        return round(days_left, 1)
    @staticmethod
    def get_ai_restock_advice(stock, total_sold):
        """AI logic to recommend restocking based on velocity."""
        if total_sold == 0 and stock > 0:
            return "📉 Overstocked: Stop buying, try a 'Clearance Sale' discount.", "warning"
        
        if total_sold == 0 and stock == 0:
            return "❓ Neutral: No data yet. Add a small test batch.", "secondary"

        # Stock-to-Sales Ratio logic
        ratio = stock / total_sold if total_sold > 0 else 0

        if ratio < 0.2: # Less than a week of stock left
            return "🚀 High Velocity: Restock IMMEDIATELY! Demand is 5x supply.", "danger"
        elif ratio < 0.5:
            return "📦 Healthy: Consider a medium restock soon.", "info"
        else:
            return "✅ Optimal: Stock levels match current demand.", "success"