from django.contrib import admin
from django.db.models import Sum
from .models import UserProfile, Stock, MarketControl, Trade

# --- 1. USER PROFILE MANAGEMENT ---
@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'balance', 'is_dark_mode')
    search_fields = ('user__username', 'user__email')
    list_editable = ('balance',)  # Admin direct balance change kar sakta hai


# --- 2. STOCK / SHARE MANAGEMENT ---
@admin.register(Stock)
class StockAdmin(admin.ModelAdmin):
    list_display = ('name', 'ticker', 'current_price', 'payout_rate', 'is_active')
    list_editable = ('current_price', 'payout_rate', 'is_active')  # Direct admin se price & payout control
    search_fields = ('name', 'ticker')


# --- 3. MARKET MANIPULATION CONTROL ---
@admin.register(MarketControl)
class MarketControlAdmin(admin.ModelAdmin):
    list_display = ('trend_mode', 'updated_at')
    
    # Isko single row rakhne ke liye taaki admin ek hi market status control kare
    def has_add_permission(self, request):
        if MarketControl.objects.exists():
            return False
        return True


# --- 4. LIVE BETS, PROFITS & COMMISSION TRACKER ---
@admin.register(Trade)
class TradeAdmin(admin.ModelAdmin):
    # Kaun, kis share pe, kitna paisa, konse direction me laga rha hai - Sab dikhega
    list_display = (
        'user', 'stock', 'amount', 'direction', 
        'strike_price', 'expiry_price', 'commission_deducted', 
        'status', 'created_at'
    )
    list_filter = ('status', 'direction', 'stock', 'created_at')
    search_fields = ('user__username', 'stock__ticker')
    readonly_fields = ('created_at',)
    
    # Dashboard par total stats dikhane ke liye (Changelist summary)
    def changelist_view(self, request, extra_context=None):
        # Saare trades ka metrics nikalne ke liye
        all_trades = Trade.objects.all()
        
        total_volume = all_trades.aggregate(Sum('amount'))['amount__sum'] or 0
        total_commission = all_trades.aggregate(Sum('commission_deducted'))['commission_deducted__sum'] or 0
        
        # Win vs Loss stats
        total_win = all_trades.filter(status='WIN').aggregate(Sum('amount'))['amount__sum'] or 0
        total_loss = all_trades.filter(status='LOSS').aggregate(Sum('amount'))['amount__sum'] or 0
        
        # Extra context jo admin template me use hoga
        my_saved_context = {
            'total_volume': total_volume,
            'total_commission': total_commission,
            'net_profit_loss': total_loss - total_win, # Jo user hara wo admin ka profit, jo user jeeta wo admin ka loss
        }
        
        extra_context = extra_context or {}
        extra_context.update(my_saved_context)
        
        return super().changelist_view(request, extra_context=extra_context)