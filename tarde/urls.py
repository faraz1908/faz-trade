from django.urls import path
from . import views

urlpatterns = [
    # Core Trading Dashboard & Home
    path('', views.home_view, name='home'),
    
    # Refactored Olymptrade-Style Authentication
    path('auth/', views.auth_view, name='auth'),
    path('logout/', views.custom_logout, name='logout'),
    
    # User Profile & Wallet Management
    path('api/update-name/', views.update_profile_name, name='update_profile_name'),
    path('api/change-password/', views.change_password_api, name='change_password_api'),
    path('api/add-funds/', views.add_funds_api, name='add_funds_api'),
    
    # Custom Stocks & Live Chart Data
    path('api/get-stocks/', views.get_active_stocks, name='get_active_stocks'),  # Frontend dropdown isi se chalega
    path('api/get-market-trend/', views.get_market_trend, name='get_market_trend'),
    
    # Binary Options Trading Logic
    path('api/place-trade/', views.place_trade_api, name='place_trade_api'),      # Trade place karne ke liye (Balance deduct hoga)
    path('api/settle-trade/', views.settle_trade_api, name='settle_trade_api'),  # Timer khatam hote hi WIN/LOSS batane ke liye
    
    # Custom Admin Panel & Market Manipulation Controls
    path('custom-admin/', views.custom_admin_dashboard, name='custom_admin_dashboard'),
    path('api/update-market-control/', views.update_market_control_api, name='update_market_control_api'),
]