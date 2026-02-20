from django.shortcuts import render, redirect
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.db.models import Q
from django.core.mail import send_mail
from django.urls import reverse
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.utils.encoding import force_bytes, force_str
from django.contrib.auth.tokens import PasswordResetTokenGenerator
from orders.models import Order
from django.shortcuts import get_object_or_404
from django.contrib.auth.tokens import default_token_generator
from django.conf import settings


from restaurant.models import Restaurant, FoodCategory, FoodItems


token_generator = PasswordResetTokenGenerator()


# =====================================================
# AUTH VIEW (REGISTER + LOGIN)
# =====================================================

def auth_view(request):

    if request.method == "POST":
        action = request.POST.get("action")

        # ================= REGISTER =================
        if action == "register":

            username = request.POST.get("username")
            email = request.POST.get("email")
            password = request.POST.get("password")
            role = request.POST.get("role")

            # Check duplicate username
            if User.objects.filter(username=username).exists():
                messages.error(request, "Username already exists")
                return redirect("auth")

            # Check duplicate email
            if User.objects.filter(email=email).exists():
                messages.error(request, "Email already exists")
                return redirect("auth")

            # Create inactive user
            user = User.objects.create_user(
                username=username,
                email=email,
                password=password,
                is_active=False
            )

            # Set role (profile created via signal)
            user.profile.role = role
            user.profile.save()

            # Generate verification link
            uid = urlsafe_base64_encode(force_bytes(user.pk))
            token = token_generator.make_token(user)

            verification_link = request.build_absolute_uri(
                reverse("verify_email", kwargs={"uidb64": uid, "token": token})
            )

            # Send email
            send_mail(
                subject="Verify Your Account",
                message=f"Click the link to verify your account:\n\n{verification_link}",
                from_email=settings.EMAIL_HOST_USER,
                recipient_list=[email],
                fail_silently=False,
            )

            messages.success(request, "Registration successful! Check your email to verify your account.")
            return redirect("auth")
        

                # ================= PASSWORD RESET =================
        elif action == "reset":

            email = request.POST.get("email")

            try:
                user = User.objects.get(email=email)

                # Generate UID
                uid = urlsafe_base64_encode(force_bytes(user.pk))

                # Generate Token
                token = default_token_generator.make_token(user)

                # Create Reset Link
                reset_link = request.build_absolute_uri(
                    reverse('password_reset_confirm', kwargs={
                        'uidb64': uid,
                        'token': token
                    })
                )

                # Send Reset Email
                send_mail(
                    subject="Password Reset - Hems Food Zone",
                    message=f"Click the link below to reset your password:\n\n{reset_link}",
                    from_email=settings.EMAIL_HOST_USER,
                    recipient_list=[email],
                    fail_silently=False,
                )

                messages.success(request, "Password reset link sent to your email.")

            except User.DoesNotExist:
                messages.error(request, "No account found with this email.")

            return redirect("auth")

        # ================= LOGIN =================
        elif action == "login":

            username = request.POST.get("username")
            password = request.POST.get("password")

            user = authenticate(request, username=username, password=password)

            if user:
                if not user.is_active:
                    messages.error(request, "Please verify your email before logging in.")
                    return redirect("auth")

                login(request, user)
                return redirect("home")

            else:
                messages.error(request, "Invalid credentials")
                return redirect("auth")

    return render(request, "users/auth.html")


# =====================================================
# LOGOUT
# =====================================================

def logout_view(request):
    logout(request)
    return redirect("auth")


# =====================================================
# PROFILE
# =====================================================

@login_required
def profile_view(request):
    return render(request, "users/profile.html")


# =====================================================
# SEARCH
# =====================================================

def search(request):

    query = request.GET.get("q", "")

    restaurants = []
    categories = []
    food_items = []

    if query:
        restaurants = Restaurant.objects.filter(
            Q(name__icontains=query) |
            Q(description__icontains=query) |
            Q(rating__icontains=query)
        ).distinct()

        categories = FoodCategory.objects.filter(
            Q(name__icontains=query) |
            Q(restaurant__name__icontains=query)
        ).distinct()

        food_items = FoodItems.objects.filter(
            Q(name__icontains=query) |
            Q(category__name__icontains=query) |
            Q(restaurant__name__icontains=query)
        ).distinct()

    return render(request, "users/search.html", {
        "query": query,
        "restaurants": restaurants,
        "categories": categories,
        "food_items": food_items,
    })


# =====================================================
# EMAIL VERIFICATION
# =====================================================

def verify_email(request, uidb64, token):

    try:
        uid = force_str(urlsafe_base64_decode(uidb64))
        user = User.objects.get(pk=uid)

        if token_generator.check_token(user, token):
            user.is_active = True
            user.save()
            messages.success(request, "Email verified successfully! You can login now.")
            return redirect("auth")

    except Exception:
        pass

    messages.error(request, "Invalid or expired verification link.")
    return redirect("auth")


