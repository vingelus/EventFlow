from django.contrib import admin
from django.urls import path
from core.views import *

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/events/', EventListView.as_view(), name='event-list'),
    path('api/events/<int:pk>/', EventDetailView.as_view(), name='event-detail'),
    path('api/venues/', VenueListView.as_view(), name='venue-list'),
    path('api/tickets/', TicketListView.as_view(), name='ticket-list'),
    path('api/inventory/', InventoryCreateView.as_view(), name='inventory-create'),
    path('api/customers/', CustomerListView.as_view(), name='customer-list'),
    path('api/sales-history/', SalesHistoryView.as_view(), name='sales-history'),
    path('api/register/', register, name='register'),
    path('api/login/', login, name='login'),
    path('api/purchase/', purchase_ticket, name='purchase'),
]