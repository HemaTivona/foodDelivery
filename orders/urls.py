from django.urls import path
from . import views

urlpatterns = [
    path('checkout/', views.checkout, name='checkout'),
    path('success/<int:order_id>/', views.order_success, name='order_success'),
    path('history/', views.order_history, name='order_history'),
    path('<int:order_id>/', views.order_detail, name='order_detail'),
    path('restaurant/', views.restaurant_orders, name='restaurant_orders'),
    path('update-status/<int:order_id>/', views.update_order_status, name='update_order_status'),
    path('complaint/<int:order_id>/', views.raise_complaint, name='raise_complaint'),

]
