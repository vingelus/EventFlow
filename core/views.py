from rest_framework import generics, permissions, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth.models import User
from django.contrib.auth import authenticate
from django.db import transaction
from .models import Venue, Event, TicketType, TicketInventory, Customer, SalesTransaction
from .serializers import (
    VenueSerializer, EventSerializer, TicketTypeSerializer,
    TicketInventorySerializer, CustomerSerializer, SalesTransactionSerializer
)


# --- LIST & DETAIL VIEWS ---

class VenueListView(generics.ListCreateAPIView):
    queryset = Venue.objects.all()
    serializer_class = VenueSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]


class EventListView(generics.ListCreateAPIView):
    queryset = Event.objects.all().select_related('venue').prefetch_related('ticket_types')
    serializer_class = EventSerializer

    def get_permissions(self):
        # Only Admins can POST (Sync) new events
        if self.request.method == 'POST':
            return [permissions.IsAdminUser()]
        return [permissions.AllowAny()]


class EventDetailView(generics.RetrieveUpdateDestroyAPIView):
    # Prefetching inventory ensures the "Remaining" count displays correctly on the frontend
    queryset = Event.objects.all().select_related('venue').prefetch_related('ticket_types__inventory')
    serializer_class = EventSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]


class TicketListView(generics.ListCreateAPIView):
    queryset = TicketType.objects.all()
    serializer_class = TicketTypeSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]


class InventoryCreateView(generics.CreateAPIView):
    queryset = TicketInventory.objects.all()
    serializer_class = TicketInventorySerializer
    # Allowed for Authenticated users to support the add-event sync script
    permission_classes = [permissions.IsAuthenticated]


class CustomerListView(generics.ListAPIView):
    queryset = Customer.objects.all()
    serializer_class = CustomerSerializer
    permission_classes = [permissions.IsAdminUser]


class SalesHistoryView(generics.ListAPIView):
    queryset = SalesTransaction.objects.all().order_by('-purchase_date')
    serializer_class = SalesTransactionSerializer
    permission_classes = [permissions.IsAdminUser]


# --- AUTHENTICATION VIEWS ---

@api_view(['POST'])
def register(request):
    username = request.data.get('username')
    email = request.data.get('email')
    password = request.data.get('password')

    if User.objects.filter(username=username).exists():
        return Response({'error': 'Username already exists'}, status=400)

    user = User.objects.create_user(username=username, email=email, password=password)
    Customer.objects.create(user=user, email=email)
    return Response({'message': 'User registered successfully'}, status=201)


@api_view(['POST'])
def login(request):
    username = request.data.get('username')
    password = request.data.get('password')
    user = authenticate(username=username, password=password)

    if user is None:
        return Response({'error': 'Invalid credentials'}, status=401)

    refresh = RefreshToken.for_user(user)
    return Response({
        'refresh': str(refresh),
        'access': str(refresh.access_token),
        'is_admin': user.is_staff or user.is_superuser,
        'username': user.username,
        'email': user.email
    })


# --- TRANSACTION VIEWS ---

@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def purchase_ticket(request):
    user = request.user
    ticket_type_id = request.data.get('ticket_type_id')
    quantity = int(request.data.get('quantity', 1))

    try:
        # 1. Verify the ticket exists
        ticket_type = TicketType.objects.get(id=ticket_type_id)

        # 2. Verify inventory exists (fixes "0 ticket inventorys" issue)
        inventory = TicketInventory.objects.get(ticket_type=ticket_type)

        # 3. FIX: Ensure a Customer profile exists for the current user
        # This prevents crashes when users like 'vinny' try to buy
        customer, created = Customer.objects.get_or_create(
            user=user,
            defaults={'email': user.email}
        )

    except TicketType.DoesNotExist:
        return Response({'error': 'Ticket type not found'}, status=404)
    except TicketInventory.DoesNotExist:
        return Response({'error': 'Inventory record missing for this ticket'}, status=400)

    # Use a database transaction to ensure data integrity during purchase
    with transaction.atomic():
        # Lock the inventory row to prevent over-selling
        inventory = TicketInventory.objects.select_for_update().get(id=inventory.id)

        if quantity > inventory.available_tickets():
            return Response(
                {'error': f'Not enough tickets. Only {inventory.available_tickets()} left.'},
                status=400
            )

        # Deduct from stock
        inventory.sold_quantity += quantity
        inventory.save()

        # Create the receipt
        SalesTransaction.objects.create(
            customer=customer,
            ticket_type=ticket_type,
            quantity=quantity,
            total_price=ticket_type.price * quantity
        )

    return Response({'message': 'Purchase successful!'}, status=status.HTTP_201_CREATED)