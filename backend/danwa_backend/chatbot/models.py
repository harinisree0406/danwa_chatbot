from django.db import models

class Shop(models.Model):
    name = models.CharField(max_length=100, unique=True)
    category = models.CharField(max_length=50)
    area = models.CharField(max_length=50)
    distance_km = models.FloatField()
    cuisine = models.CharField(max_length=50, default="")
    address = models.CharField(max_length=200, default="")
    phone = models.CharField(max_length=20, default="")
    opens = models.CharField(max_length=10, default="")
    closes = models.CharField(max_length=10, default="")
    rating = models.FloatField(default=0)
    delivery = models.BooleanField(default=True)

class MenuItem(models.Model):
    shop = models.ForeignKey(Shop, on_delete=models.CASCADE)
    name = models.CharField(max_length=100)
    price = models.PositiveIntegerField()
    is_veg = models.BooleanField()

class ChatSession(models.Model):
    session_id = models.CharField(max_length=100, unique=True)
    shop = models.ForeignKey(Shop, null=True, blank=True, on_delete=models.SET_NULL)

class CartItem(models.Model):
    session = models.ForeignKey(ChatSession, on_delete=models.CASCADE)
    item = models.ForeignKey(MenuItem, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=0)