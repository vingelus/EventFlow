from django.contrib import admin
from .models import Venue, Event, TicketType, TicketInventory, Customer, SalesTransaction

@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ('name', 'date', 'time', 'venue')

@admin.register(Venue)
class VenueAdmin(admin.ModelAdmin):
    list_display = ('name', 'location')

admin.site.register(TicketType)
admin.site.register(TicketInventory)
admin.site.register(Customer)
admin.site.register(SalesTransaction)