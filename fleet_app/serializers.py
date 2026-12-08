from rest_framework import serializers
from django.contrib.auth.models import User
from .models import Ship, PlayerShip, Event, SignUp

class UserSerializer(serializers.ModelSerializer):
    """Serializer dla uzytkownika (gracza) powiazanego z systemem auth."""
    class Meta:
        model = User
        fields = ['id', 'username', 'email']


class ShipSerializer(serializers.ModelSerializer):
    """Serializer dla ogolnych typów/klas statkow dostępnych w grze."""
    class Meta:
        model = Ship
        fields = '__all__'


class PlayerShipSerializer(serializers.ModelSerializer):
    """Serializer dla konkretnych statków należących do graczy."""
    # Zwraca pełne informacje o typie statku przy GET, ale przy zapisu przyjmuje tylko ID (id_statku)
    ship_details = ShipSerializer(source='ship', read_only=True)
    owner_details = UserSerializer(source='user', read_only=True)

    class Meta:
        model = PlayerShip
        fields = ['id', 'user', 'owner_details', 'ship', 'ship_details', 'name', 'level']
        extra_kwargs = {
            'user': {'write_only': True},
            'ship': {'write_only': True}
        }


class SignUpSerializer(serializers.ModelSerializer):
    """Serializer dla zapisów na konkretne wydarzenia (Event)."""
    player_details = UserSerializer(source='user', read_only=True)
    ship_details = PlayerShipSerializer(source='player_ship', read_only=True)

    class Meta:
        model = SignUp
        fields = ['id', 'event', 'user', 'player_details', 'player_ship', 'ship_details', 'signed_up_at', 'status']
        read_only_fields = ['signed_up_at']
        extra_kwargs = {
            'event': {'write_only': True},
            'user': {'write_only': True},
            'player_ship': {'write_only': True}
        }

    def validate(self, attrs):
        """
        Logika biznesowa zgodna z wytycznymi projektu (np. sprawdzanie dostępności miejsc)
        oraz walidacja poprawności danych.
        """
        event = attrs.get('event')
        user = attrs.get('user')
        player_ship = attrs.get('player_ship')

        # 1. Walidacja: Czy statek należy do zapisującego się użytkownika?
        if player_ship and player_ship.user != user:
            raise serializers.ValidationError(
                {"player_ship": "Możesz zapisać się tylko przy użyciu własnego statku."}
            )

        # 2. Walidacja: Czy użytkownik nie jest już zapisany na to wydarzenie?
        if SignUp.objects.filter(event=event, user=user).exists():
            raise serializers.ValidationError(
                {"user": "Jesteś już zapisany na to wydarzenie."}
            )

        # 3. Logika biznesowa: Sprawdzenie limitu miejsc na wydarzenie (zbieżne z wytycznymi z PDF)
        if event.max_slots and event.signups.count() >= event.max_slots:
            raise serializers.ValidationError(
                {"event": "Brak wolnych miejsc na to wydarzenie."}
            )

        return attrs


class EventSerializer(serializers.ModelSerializer):
    """Serializer dla wydarzeń flotowych (Event) wraz z listą zapisanych osób."""
    # Pobiera powiązane wpisy SignUp (użyj pokrewnego zapytania via related_name='signups' w modelu Event)
    slots_taken = serializers.SerializerMethodField()
    attendees = SignUpSerializer(source='signups', many=True, read_only=True)

    class Meta:
        model = Event
        fields = [
            'id', 'title', 'description', 'event_type', 'status', 
            'start_time', 'end_time', 'max_slots', 'slots_taken', 'attendees'
        ]

    def get_slots_taken(self, obj):
        """Zwraca aktualną liczbę zajętych miejsc."""
        return obj.signups.count()

    def validate(self, data):
        """Walidacja czasu trwania wydarzenia."""
        if data.get('start_time') and data.get('end_time'):
            if data['start_time'] >= data['end_time']:
                raise serializers.ValidationError(
                    {"end_time": "Czas zakończenia wydarzenia musi być późniejszy niż czas rozpoczęcia."}
                )
        return data
