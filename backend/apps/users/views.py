"""
User authentication views with security hardening.
"""

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_protect
from django.http import JsonResponse, HttpResponse
from django.urls import reverse
from django.utils import timezone
from django.contrib import messages
from datetime import timedelta
import logging
from .models import User, AuditLog
from .forms import SecureUserCreationForm, SecureLoginForm, UserProfileForm, PasswordChangeForm

logger = logging.getLogger(__name__)


def get_client_ip(request):
    """Extract client IP address."""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip


def get_user_agent(request):
    """Extract user agent."""
    return request.META.get('HTTP_USER_AGENT', '')


def log_audit(user, action, request, details=None):
    """Log user action for audit trail."""
    AuditLog.objects.create(
        user=user,
        action=action,
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
        details=details or {}
    )


@csrf_protect
@require_http_methods(["GET", "POST"])
def register(request):
    """User registration view."""
    
    if request.user.is_authenticated:
        return redirect('salary:home')
    
    if request.method == 'POST':
        form = SecureUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.ip_address = get_client_ip(request)
            user.user_agent = get_user_agent(request)
            user.save()
            
            log_audit(user, 'registration', request, {'email': user.email})
            
            messages.success(request, 'Registration successful! Please log in.')
            return redirect('users:login')
    else:
        form = SecureUserCreationForm()
    
    return render(request, 'auth/register.html', {'form': form})


@csrf_protect
@require_http_methods(["GET", "POST"])
def login_view(request):
    """User login view with security measures."""
    
    if request.user.is_authenticated:
        return redirect('salary:home')
    
    if request.method == 'POST':
        form = SecureLoginForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data['email']
            password = form.cleaned_data['password']
            
            try:
                user = User.objects.get(email=email)
            except User.DoesNotExist:
                logger.warning(f'Login attempt with non-existent email: {email}')
                messages.error(request, 'Invalid email or password.')
                return render(request, 'auth/login.html', {'form': form})
            
            # Check if account is locked
            if user.is_locked:
                if user.locked_until and timezone.now() < user.locked_until:
                    messages.error(request, 'Account is locked. Try again later.')
                    log_audit(user, 'login_attempt', request, {'status': 'locked'})
                    return render(request, 'auth/login.html', {'form': form})
                else:
                    user.unlock_account()
            
            # Authenticate user
            user = authenticate(request, username=email, password=password)
            
            if user is not None:
                if not user.is_active:
                    messages.error(request, 'This account is inactive.')
                    return render(request, 'auth/login.html', {'form': form})
                
                login(request, user)
                user.failed_login_attempts = 0
                user.last_login_attempt = timezone.now()
                user.ip_address = get_client_ip(request)
                user.save(update_fields=['failed_login_attempts', 'last_login_attempt', 'ip_address'])
                
                log_audit(user, 'login', request)
                messages.success(request, 'Logged in successfully!')
                
                # Redirect to next page or home
                next_url = request.GET.get('next', 'salary:home')
                return redirect(next_url)
            else:
                # Increment failed attempts
                user.failed_login_attempts += 1
                
                # Lock account after 5 failed attempts
                if user.failed_login_attempts >= 5:
                    user.lock_account()
                    messages.error(request, 'Too many failed login attempts. Account locked for 1 hour.')
                    log_audit(user, 'account_locked', request)
                else:
                    user.last_login_attempt = timezone.now()
                    user.save(update_fields=['failed_login_attempts', 'last_login_attempt'])
                    attempts_left = 5 - user.failed_login_attempts
                    messages.error(
                        request,
                        f'Invalid email or password. {attempts_left} attempts remaining.'
                    )
                    log_audit(user, 'login_attempt', request, {'status': 'failed', 'attempts': user.failed_login_attempts})
    else:
        form = SecureLoginForm()
    
    return render(request, 'auth/login.html', {'form': form})


@require_http_methods(["POST"])
@login_required(login_url='users:login')
def logout_view(request):
    """User logout view."""
    
    log_audit(request.user, 'logout', request)
    logout(request)
    messages.success(request, 'Logged out successfully!')
    return redirect('salary:home')


@login_required(login_url='users:login')
@require_http_methods(["GET", "POST"])
def profile(request):
    """User profile view."""
    
    if request.method == 'POST':
        form = UserProfileForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            log_audit(request.user, 'profile_updated', request)
            messages.success(request, 'Profile updated successfully!')
            return redirect('users:profile')
    else:
        form = UserProfileForm(instance=request.user)
    
    return render(request, 'auth/profile.html', {'form': form})


@login_required(login_url='users:login')
@require_http_methods(["GET", "POST"])
def change_password(request):
    """Change password view."""
    
    if request.method == 'POST':
        form = PasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            new_password = form.cleaned_data['new_password1']
            request.user.set_password(new_password)
            request.user.save()
            
            log_audit(request.user, 'password_change', request)
            messages.success(request, 'Password changed successfully!')
            
            # Re-authenticate with new password
            login(request, request.user)
            return redirect('users:profile')
    else:
        form = PasswordChangeForm(request.user)
    
    return render(request, 'auth/change_password.html', {'form': form})
