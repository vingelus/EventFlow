from django.db import models
from django.contrib.auth.models import User

class Venue(models.Model):
    name = models.CharField(max_length=255)
    location = models.CharField(max_length=255)
    def __str__(self): return self.name

class Event(models.Model):
    name = models.CharField(max_length=255)
    description = models.TextField()
    date = models.DateField()
    time = models.TimeField()
    venue = models.ForeignKey(Venue, on_delete=models.CASCADE)
    image = models.URLField(blank=True, null=True)
    def __str__(self): return self.name

class TicketType(models.Model):
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name='ticket_types')
    name = models.CharField(max_length=100)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    def __str__(self): return f"{self.event.name} - {self.name}"

class TicketInventory(models.Model):
    ticket_type = models.OneToOneField(TicketType, on_delete=models.CASCADE, related_name='inventory')
    total_quantity = models.IntegerField()
    sold_quantity = models.IntegerField(default=0)
    def available_tickets(self): return self.total_quantity - self.sold_quantity

class Customer(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    email = models.EmailField()

class SalesTransaction(models.Model):
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE)
    ticket_type = models.ForeignKey(TicketType, on_delete=models.CASCADE)
    quantity = models.IntegerField()
    total_price = models.DecimalField(max_digits=10, decimal_places=2)
    purchase_date = models.DateTimeField(auto_now_add=True)