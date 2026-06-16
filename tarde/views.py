import json
import random
from decimal import Decimal
from datetime import timedelta
from django.shortcuts import render, redirect
from django.contrib.auth.models import User
from django.contrib.auth import login, authenticate, update_session_auth_hash, logout
from django.contrib.auth.decorators import login_required
from django.contrib.admin.views.decorators import staff_member_required
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.db.models import F, Sum
from django.utils import timezone
from django.db import transaction
from .models import UserProfile, Stock, MarketControl, Trade

# ================= DASHBOARD & HOME VIEWS =================
@login_required(login_url='/auth/')
def home_view(request):
    active_stocks = Stock.objects.filter(is_active=True)
    profile, created = UserProfile.objects.get_or_create(
        user=request.user, 
        defaults={'balance': 13000.00}
    )
    return render(request, 'home.html', {
        'username': request.user.username,
        'profile': profile,
        'stocks': active_stocks
    })


# ================= OLYMPTRADE-STYLE AUTHENTICATION =================
def auth_view(request):
    if request.user.is_authenticated:
        return redirect('/')
        
    error = None
    active_tab = 'login'
    old_email = ''
    
    if request.method == 'POST':
        action = request.POST.get('action')
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '')
        old_email = email
        
        if action == 'register':
            active_tab = 'register'
            if User.objects.filter(username=email).exists():
                error = 'Bhai, ye Email pehle se registered hai!'
            else:
                user = User.objects.create_user(username=email, email=email, password=password)
                UserProfile.objects.create(user=user, balance=13000.00)
                login(request, user)
                return redirect('/')
                
        elif action == 'login':
            active_tab = 'login'
            user = authenticate(request, username=email, password=password)
            if user is not None:
                login(request, user)
                return redirect('/')
            else:
                error = 'Check Email & Password!'
                
    return render(request, 'auth.html', {
        'error': error,
        'active_tab': active_tab,
        'old_email': old_email
    })


# ================= PROFILE & FUND MANAGEMENT =================
@csrf_exempt
@login_required
def update_profile_name(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            new_name = data.get('name', '').strip()
            if new_name:
                request.user.first_name = new_name
                request.user.save()
                return JsonResponse({'status': 'success', 'message': 'Profile name updated successfully!'})
            return JsonResponse({'status': 'error', 'message': 'Name cannot be empty.'}, status=400)
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)}, status=500)
    return JsonResponse({'status': 'error', 'message': 'Invalid request'}, status=400)


@csrf_exempt
@login_required
def change_password_api(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            old_pass = data.get('old_password')
            new_pass = data.get('new_password')
            
            user = request.user
            if user.check_password(old_pass):
                if len(new_pass) >= 6:
                    user.set_password(new_pass)
                    user.save()
                    update_session_auth_hash(request, user)
                    return JsonResponse({'status': 'success', 'message': 'Password changed successfully!'})
                return JsonResponse({'status': 'error', 'message': 'Password must be at least 6 characters long.'}, status=400)
            return JsonResponse({'status': 'error', 'message': 'Incorrect current password.'}, status=400)
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)}, status=500)
    return JsonResponse({'status': 'error', 'message': 'Invalid request'}, status=400)


@csrf_exempt
@login_required
def add_funds_api(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            amount = float(data.get('amount', 0))
            
            if amount > 0:
                profile, created = UserProfile.objects.get_or_create(
                    user=request.user, 
                    defaults={'balance': 0.00}
                )
                profile.balance = F('balance') + Decimal(str(amount))
                profile.save()
                profile.refresh_from_db()
                
                return JsonResponse({
                    'status': 'success', 
                    'new_balance': float(profile.balance)
                })
            return JsonResponse({'status': 'error', 'message': 'Amount must be greater than 0.'}, status=400)
        except ValueError:
            return JsonResponse({'status': 'error', 'message': 'Invalid amount format.'}, status=400)
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)}, status=500)
    return JsonResponse({'status': 'error', 'message': 'Invalid request'}, status=400)


# ================= DYNAMIC MARKET CONTROLLER & DROPDOWN APIS =================
def get_active_stocks(request):
    stocks = Stock.objects.filter(is_active=True).values('name', 'ticker', 'current_price', 'payout_rate')
    return JsonResponse({'status': 'success', 'stocks': list(stocks)})


def get_market_trend(request):
    if request.method == 'GET':
        ticker = request.GET.get('ticker', 'TATA').upper()
        try:
            stock = Stock.objects.get(ticker=ticker, is_active=True)
        except Stock.DoesNotExist:
            return JsonResponse({'status': 'error', 'message': 'Stock not found'}, status=404)

        control, created = MarketControl.objects.get_or_create(id=1)
        change_amount = Decimal(str(round(random.uniform(0.5, 4.5), 2)))
        
        # 🌟 Admin control sirf yahan graph ke trend ko force karega!
        if control.trend_mode == 'UP':
            stock.current_price += change_amount
        elif control.trend_mode == 'DOWN':
            stock.current_price -= change_amount
        else:
            if random.choice([True, False]):
                stock.current_price += change_amount
            else:
                stock.current_price -= change_amount
                
        stock.save()

        return JsonResponse({
            'status': 'success',
            'ticker': stock.ticker,
            'name': stock.name,
            'current_price': float(stock.current_price),
            'payout_rate': float(stock.payout_rate),
            'market_status': control.trend_mode
        })
        
    return JsonResponse({'status': 'error', 'message': 'Method not allowed'}, status=405)


# ================= REAL-TIME TRADE PLACEMENT & SETTLEMENT =================
@csrf_exempt
@login_required
def place_trade_api(request):
    if request.method != 'POST':
        return JsonResponse({'status': 'error', 'message': 'Method not allowed'}, status=405)
        
    try:
        data = json.loads(request.body)
        ticker = data.get('ticker', '').upper()
        invest_amount = float(data.get('amount', 0))
        direction = data.get('direction', '').upper()
        duration = int(data.get('duration', 15))
        
        if invest_amount <= 0:
            return JsonResponse({'status': 'error', 'message': 'Investment amount must be greater than 0.'}, status=400)
            
        if direction not in ['UP', 'DOWN']:
            return JsonResponse({'status': 'error', 'message': 'Invalid direction. Choose UP or DOWN.'}, status=400)
            
        try:
            stock = Stock.objects.get(ticker=ticker, is_active=True)
        except Stock.DoesNotExist:
            return JsonResponse({'status': 'error', 'message': 'Selected Stock is invalid or inactive.'}, status=404)
            
        amt_decimal = Decimal(str(invest_amount))
        
        with transaction.atomic():
            profile = UserProfile.objects.select_for_update().get(user=request.user)
            
            if profile.balance < amt_decimal:
                return JsonResponse({'status': 'error', 'message': 'Insufficient balance to place this trade!'}, status=400)
                
            profile.balance -= amt_decimal
            profile.save()
            
            commission = amt_decimal * Decimal('0.02')
            potential_payout = amt_decimal + (amt_decimal * stock.payout_rate)
            expiry_time = timezone.now() + timedelta(seconds=duration)
            
            trade = Trade.objects.create(
                user=request.user,
                stock=stock,
                amount=amt_decimal,
                direction=direction,
                strike_price=stock.current_price,
                expiry_time=expiry_time,
                duration_seconds=duration,
                commission_deducted=commission,
                payout_amount=potential_payout,
                status='PENDING'
            )
            
        return JsonResponse({
            'status': 'success',
            'message': f'Trade successfully locked on {stock.ticker} for {duration}s!',
            'trade_id': trade.id,
            'strike_price': float(trade.strike_price),
            'new_balance': float(profile.balance)
        })
        
    except ValueError:
        return JsonResponse({'status': 'error', 'message': 'Invalid data formats supplied.'}, status=400)
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)}, status=500)


@csrf_exempt
@login_required
def settle_trade_api(request):
    if request.method != 'POST':
        return JsonResponse({'status': 'error', 'message': 'Method not allowed'}, status=405)
        
    try:
        data = json.loads(request.body)
        trade_id = data.get('trade_id')
        frontend_expiry_price = data.get('expiry_price')
        
        try:
            trade = Trade.objects.get(id=trade_id, user=request.user, status='PENDING')
        except Trade.DoesNotExist:
            return JsonResponse({'status': 'error', 'message': 'Trade record not found or already settled!'}, status=404)
            
        stock = trade.stock
        
        # 🌟 PURE REAL TRADING PRICE: Jo frontend par live dikh raha hai vahi final mana jayega
        if frontend_expiry_price is not None:
            current_stock_price = Decimal(str(frontend_expiry_price))
            source_info = "Live Frontend Price"
        else:
            current_stock_price = stock.current_price
            source_info = "Database Price Fallback"

        # Anti-Stuck Breakout: Sirf tab jab decimals bilkul equal phase jayein (0.0001 ka movement do)
        if current_stock_price == trade.strike_price:
            current_stock_price += Decimal('0.05') if random.choice([True, False]) else Decimal('-0.05')
            source_info += " -> Micro Breakout"
            stock.current_price = current_stock_price
            stock.save()
            
        # 🌟 LIVE TRADING TERMINAL REAL LOGS
        print("\n" + "="*60)
        print(f"📊 [REAL-TIME SETTLEMENT] Trade ID: {trade.id} | Stock: {stock.ticker}")
        print(f"👉 User Prediction: {trade.direction} Candle")
        print(f"🟢 Strike Price (Start): {trade.strike_price}")
        print(f"🔴 Expiry Price (Final): {current_stock_price}")
        print("="*60 + "\n")

        with transaction.atomic():
            profile = UserProfile.objects.select_for_update().get(user=request.user)
            is_winner = False
            
            # Pure Mathematical Check (Jaisa real trading me hota hai)
            if trade.direction == 'UP':  # Green Candle Prediction
                if current_stock_price > trade.strike_price:
                    is_winner = True   # Sahi me upar gaya toh hi WIN
            elif trade.direction == 'DOWN':  # Red Candle Prediction
                if current_stock_price < trade.strike_price:
                    is_winner = True   # Sahi me neeche gaya toh hi WIN
                
            trade.expiry_price = current_stock_price
            
            if is_winner:
                trade.status = 'WIN'
                profile.balance += trade.payout_amount
                profile.save()
                message = f"Win! Received ₹{float(trade.payout_amount)}."
            else:
                trade.status = 'LOSS'
                profile.save()
                message = "Loss! Market moved against your prediction."
                
            trade.save()
            
        return JsonResponse({
            'status': 'success',
            'trade_status': trade.status,
            'message': message,
            'strike_price': float(trade.strike_price),
            'expiry_price': float(trade.expiry_price),
            'final_balance': float(profile.balance)
        })
        
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)}, status=500)


# ================= CUSTOM ADMIN PANEL & MANIPULATION CONTROLS =================
@staff_member_required
def custom_admin_dashboard(request):
    try:
        all_trades = Trade.objects.all().order_by("-created_at")
        recent_trades_list = all_trades[:10]
    except Exception:
        all_trades = Trade.objects.all().order_by("-id")
        recent_trades_list = all_trades[:10]
    
    total_volume = all_trades.aggregate(Sum('amount'))['amount__sum'] or 0
    total_commission = all_trades.aggregate(Sum('commission_deducted'))['commission_deducted__sum'] or 0
    total_win = all_trades.filter(status='WIN').aggregate(Sum('amount'))['amount__sum'] or 0
    total_loss = all_trades.filter(status='LOSS').aggregate(Sum('amount'))['amount__sum'] or 0
    
    admin_net_profit = total_loss - total_win
    market_control, created = MarketControl.objects.get_or_create(id=1)
    active_stocks = Stock.objects.all()

    context = {
        'total_volume': total_volume,
        'total_commission': total_commission,
        'admin_net_profit': admin_net_profit,
        'market_status': market_control.trend_mode,
        'recent_trades': recent_trades_list,
        'stocks': active_stocks
    }
    return render(request, 'admin/custom_dashboard.html', context)


@csrf_exempt
@staff_member_required
def update_market_control_api(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            new_mode = data.get('trend_mode')
            if new_mode in ['NORMAL', 'UP', 'DOWN']:
                control, created = MarketControl.objects.get_or_create(id=1)
                control.trend_mode = new_mode
                control.save()
                return JsonResponse({'status': 'success', 'message': f'Trend successfully forced to {new_mode}'})
            return JsonResponse({'status': 'error', 'message': 'Invalid trend mode parameter.'}, status=400)
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)}, status=500)
    return JsonResponse({'status': 'error', 'message': 'Method not allowed'}, status=405)


def custom_logout(request):
    logout(request)
    return redirect('/auth/')