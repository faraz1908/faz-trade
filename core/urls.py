from django.contrib import admin
from django.urls import path
from tarde import views  # <-- Best approach, view file clean rehti hai

urlpatterns = [
    # Admin Panel (Standard Django & Custom)
    path('admin/', admin.site.urls),
    path('custom-admin/', views.custom_admin_dashboard, name='custom_admin_dashboard'),
    
    # Core Trading Dashboard & Home
    path('', views.home_view, name='home'),
    
    # New Olymptrade-Style Authentication
    path('auth/', views.auth_view, name='auth'),
    path('logout/', views.custom_logout, name='logout'),
    
    # User Profile & Wallet Management
    path('api/update-name/', views.update_profile_name, name='update_profile_name'),
    path('api/change-password/', views.change_password_api, name='change_password_api'),
    path('api/add-funds/', views.add_funds_api, name='add_funds_api'),
    
    # Custom Stocks & Live Chart Data
    path('api/get-stocks/', views.get_active_stocks, name='get_active_stocks'),
    path('api/get-market-trend/', views.get_market_trend, name='get_market_trend'),
    
    # Binary Options Trading Logic
    path('api/place-trade/', views.place_trade_api, name='place_trade_api'),
    path('api/settle-trade/', views.settle_trade_api, name='settle_trade_api'),
    path('api/update-market-control/', views.update_market_control_api, name='update_market_control_api'),
]