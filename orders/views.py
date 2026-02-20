from django.shortcuts import render

# Create your views here.
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.db import transaction
from cart.models import Cart
from orders.models import Order, OrderItem
from orders.models import Complaint
from django.contrib import messages
from django.core.mail import send_mail
from django.conf import settings

@login_required
@transaction.atomic
def checkout(request):
    cart_items = Cart.objects.filter(user=request.user)

    if not cart_items.exists():
        return redirect('view_cart')

    restaurant = cart_items.first().food.restaurant
    total_price = sum(item.get_total_price() for item in cart_items)

    order = Order.objects.create(
        user=request.user,
        restaurant=restaurant,
        total_price=total_price
    )

    for item in cart_items:
        OrderItem.objects.create(
            order=order,
            food=item.food,
            quantity=item.quantity,
            price=item.food.price
        )

    cart_items.delete()
    return redirect('order_success', order_id=order.id)


@login_required
def order_success(request, order_id):
    messages.success(request, "Order placed successfully!")
    return redirect('order_detail', order_id=order_id)

@login_required
def order_history(request):
    orders = Order.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'orders/orders.html', {'orders': orders})


@login_required
def order_detail(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)
    return render(request, 'orders/orders.html', {'order': order})


@login_required
def restaurant_orders(request):
    orders = Order.objects.filter(
        restaurant__owner=request.user
    ).order_by('created_at')
    return render(request, 'orders/orders.html', {'orders': orders})


@login_required
def update_order_status(request, order_id):
    order = get_object_or_404(
        Order,
        id=order_id,
        restaurant__owner=request.user
    )

    if request.method == 'POST':
        order.status = request.POST.get('status')
        order.save()

    return redirect('restaurant_orders')

@login_required
def raise_complaint(request, order_id):

    order = get_object_or_404(Order, id=order_id, user=request.user)

    if order.status != "DELIVERED":
        messages.error(request, "Complaint allowed only for delivered orders.")
        return redirect('order_detail', order_id=order.id)

    if request.method == "POST":

        # Prevent duplicate complaint
        if order.complaint_set.exists():
            messages.error(request, "Complaint already submitted for this order.")
            return redirect('order_detail', order_id=order.id)

        subject = request.POST.get("subject")
        message = request.POST.get("message")

        complaint = Complaint.objects.create(
            user=request.user,
            order=order,
            subject=subject,
            message=message
        )

        # ✅ Send email to admin
        send_mail(
            subject=f"New Complaint for Order #{order.id}",
            message=f"""
            Complaint Details:

            User: {request.user.username}
            Email: {request.user.email}
            Order ID: {order.id}
            Subject: {subject}
            Message: {message}
            """,
            from_email=settings.EMAIL_HOST_USER,
            recipient_list=['admin_email@gmail.com'],  # Replace with admin email
            fail_silently=False,
        )

        # ✅ Send confirmation email to user
        send_mail(
            subject="Complaint Received - Food App",
            message=f"""
            Hello {request.user.username},

            We have received your complaint for Order #{order.id}.
            Our support team will review it shortly.

            Thank you for your patience.
            """,
            from_email=settings.EMAIL_HOST_USER,
            recipient_list=[request.user.email],
            fail_silently=False,
        )

        messages.success(
            request,
            "Your complaint has been submitted successfully. We will get back to you soon."
        )

        return redirect('order_detail', order_id=order.id)

    return redirect('order_detail', order_id=order.id)
