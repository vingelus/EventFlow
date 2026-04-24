from rest_framework import serializers
from .models import Venue, Event, TicketType, TicketInventory, Customer, SalesTransaction

class VenueSerializer(serializers.ModelSerializer):
    class Meta:
        model = Venue
        fields = '__all__'

class TicketInventorySerializer(serializers.ModelSerializer):
    available = serializers.SerializerMethodField()

    class Meta:
        model = TicketInventory
        fields = ['id', 'ticket_type', 'total_quantity', 'sold_quantity', 'available']
        extra_kwargs = {
            'sold_quantity': {'read_only': True}
        }

    def get_available(self, obj):
        return obj.available_tickets()

class TicketTypeSerializer(serializers.ModelSerializer):
    inventory = TicketInventorySerializer(read_only=True)

    class Meta:
        model = TicketType
        fields = ['id', 'name', 'price', 'inventory', 'event']
        # CRITICAL FIX: Make these not required so PUT requests with
        # only price/inventory data don't trigger validation errors
        extra_kwargs = {
            'name': {'required': False},
            'event': {'required': False}
        }

class EventSerializer(serializers.ModelSerializer):
    venue = VenueSerializer(read_only=True)
    venue_id = serializers.PrimaryKeyRelatedField(
        queryset=Venue.objects.all(),
        source='venue',
        write_only=True
    )
    # Removed read_only=True to allow the PUT request to send nested data
    ticket_types = TicketTypeSerializer(many=True, required=False)

    class Meta:
        model = Event
        fields = ['id', 'name', 'description', 'date', 'time', 'venue', 'venue_id', 'image', 'ticket_types']

    def update(self, instance, validated_data):
        # 1. Update standard event fields
        instance.name = validated_data.get('name', instance.name)
        instance.description = validated_data.get('description', instance.description)
        instance.date = validated_data.get('date', instance.date)
        instance.time = validated_data.get('time', instance.time)
        instance.image = validated_data.get('image', instance.image)

        # Handle venue update if provided via venue_id
        if 'venue' in validated_data:
            instance.venue = validated_data.get('venue')

        instance.save()

        # 2. Handle nested updates for Price and Inventory
        # We pull from self.initial_data to ensure we get the nested dictionary raw
        ticket_data = self.initial_data.get('ticket_types', [])
        for data in ticket_data:
            tier_id = data.get('id')
            if tier_id:
                try:
                    ticket_type = TicketType.objects.get(id=tier_id, event=instance)

                    # Explicitly update the price
                    if 'price' in data:
                        ticket_type.price = data['price']
                    ticket_type.save()

                    # Explicitly update the related inventory
                    if 'inventory' in data:
                        inv_qty = data['inventory'].get('total_quantity')
                        inventory = ticket_type.inventory
                        inventory.total_quantity = inv_qty
                        inventory.save()
                except (TicketType.DoesNotExist, TicketInventory.DoesNotExist):
                    continue

        return instance

class CustomerSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source='user.username', read_only=True)

    class Meta:
        model = Customer
        fields = ['id', 'username', 'email']

class SalesTransactionSerializer(serializers.ModelSerializer):
    purchase_date = serializers.DateTimeField(format="%b %d, %Y, %I:%M %p", read_only=True)
    customer_name = serializers.CharField(source='customer.user.username', read_only=True)
    event_name = serializers.CharField(source='ticket_type.event.name', read_only=True)
    ticket_type_name = serializers.CharField(source='ticket_type.name', read_only=True)

    class Meta:
        model = SalesTransaction
        fields = ['id', 'customer_name', 'event_name', 'ticket_type_name', 'quantity', 'total_price', 'purchase_date']