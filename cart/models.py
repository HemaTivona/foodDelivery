from django.db import models

# Create your models here.
from django.db import models
from django.contrib.auth.models import User
from restaurant.models import FoodItems

class Cart(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    food = models.ForeignKey(FoodItems, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)

    class Meta:
        unique_together = ('user', 'food')

    def __str__(self):
        return f"{self.food.name} - {self.quantity}"

    def get_total_price(self):
        return self.food.price * self.quantity
