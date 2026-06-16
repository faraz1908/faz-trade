from django.db import models
from django.contrib.auth.models import User

# --- USER PROFILE ---
class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    balance = models.DecimalField(max_digits=10, decimal_places=2, default=13000.00)
    is_dark_mode = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.user.username} - ₹{self.balance}"


# --- CUSTOM STOCKS / SHARES ---
class Stock(models.Model):
    name = models.CharField(max_length=100)
    ticker = models.CharField(max_length=10)
    current_price = models.DecimalField(max_digits=10, decimal_places=2)
    payout_rate = models.DecimalField(max_digits=4, decimal_places=2, default=0.85, help_text="0.85 ka matlab 85% profit payout")
    is_active = models.BooleanField(default=True, help_text="Kya is stock me trading allowed hai?")

    def __str__(self):
        return f"{self.name} ({self.ticker}) - ₹{self.current_price}"


# --- ADMIN MANIPULATION CONTROL MODEL ---
class MarketControl(models.Model):
    TREND_CHOICES = [
        ('NORMAL', 'Normal Market (Real Feed)'),
        ('UP', 'Force UP (Pump Green Candles)'),
        ('DOWN', 'Force DOWN (Dump Red Candles)'),
    ]
    trend_mode = models.CharField(max_length=10, choices=TREND_CHOICES, default='NORMAL')
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Market Status: {self.get_trend_mode_display()}"

    class Meta:
        verbose_name = "Market Control"
        verbose_name_plural = "Market Control"


# --- DETAILED LIVE & HISTORICAL TRADES LOGGER ---
class Trade(models.Model):
    STATUS_CHOICES = [
        ('PENDING', 'Pending (Running Trade)'),
        ('WIN', 'Win (Profit Secured)'),
        ('LOSS', 'Loss (Out of Money)'),
    ]
    DIRECTION_CHOICES = [
        ('UP', 'Higher (Green Candle)'),
        ('DOWN', 'Lower (Red)'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="trades")
    stock = models.ForeignKey(Stock, on_delete=models.CASCADE, related_name="trades")
    amount = models.DecimalField(max_digits=10, decimal_places=2, help_text="User ne kitne paise lagaye")
    direction = models.CharField(max_length=10, choices=DIRECTION_CHOICES)
    
    strike_price = models.DecimalField(max_digits=10, decimal_places=2, help_text="Entry lete waqt stock ka price")
    expiry_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, help_text="Trade khatam hote waqt ka price")
    
    # --- UPDATE: Added expiry_time field to fix the unexpected keyword argument error ---
    expiry_time = models.DateTimeField(null=True, blank=True, help_text="Trade kab khatam hoga (Exact Timestamp)")
    
    duration_seconds = models.IntegerField(default=15, help_text="Trade kitne second ka hai (e.g., 15s, 60s)")
    commission_deducted = models.DecimalField(max_digits=10, decimal_places=2, default=0.00, help_text="2% platform commission fee")
    payout_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0.00, help_text="Potential win amount (Amount + 85% Profit)")
    
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='PENDING')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} | {self.stock.ticker} | ₹{self.amount} | {self.status}"