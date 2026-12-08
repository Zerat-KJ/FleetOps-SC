from django.shortcuts import get_object_or_404  # <-- BRAKOWAŁO (potrzebne do pobierania obiektów)
from django.db import transaction 
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework import status
from .models import Event, Ship, PlayerShip, SignUp
from .serializers import EventSerializer, ShipSerializer, PlayerShipSerializer, SignUpSerializer 

# Endpoint do wydarzen
@api_view(['GET', 'POST'])
def event_list_api(request):
    """Pobieranie listy wszystkich wydarzeń lub tworzenie nowego."""
    if request.method == 'GET':
        events = Event.objects.all()
        serializer = EventSerializer(events, many=True)
        return Response(serializer.data)
        
    elif request.method == 'POST':
        # Tylko zalogowani użytkownicy mogą tworzyć wydarzenia
        if not request.user.is_authenticated:
            return Response({"error": "Musisz być zalogowany, aby stworzyć wydarzenie."}, status=status.HTTP_401_UNAUTHORIZED)
            
        serializer = EventSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
# Endpoint edycji i usuwania
@api_view(['GET', 'PUT', 'DELETE'])
def event_detail_api(request, pk):
    """Podglad, edycja lub usuwanie konkretnego wydarzenia."""
    event = get_object_or_404(Event, pk=pk)
    
    if request.method == 'GET':
        serializer = EventSerializer(event)
        return Response(serializer.data)
        
    elif request.method == 'PUT':
        if not request.user.is_authenticated:
            return Response({"error": "Brak uprawnień."}, status=status.HTTP_401_UNAUTHORIZED)
        serializer = EventSerializer(event, data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        
    elif request.method == 'DELETE':
        if not request.user.is_authenticated:
            return Response({"error": "Brak uprawnień."}, status=status.HTTP_401_UNAUTHORIZED)
        event.delete()
        return Response({"message": "Wydarzenie zostało usunięte."}, status=status.HTTP_204_NO_CONTENT)


# --Obsluga statkow
# Lista
@api_view(['GET', 'POST'])
def ship_list_api(request):
    """Lista ogolna statkow z gry Star Citizen dostępnych w bazie."""
    if request.method == 'GET':
        ships = Ship.objects.all()
        serializer = ShipSerializer(ships, many=True)
        return Response(serializer.data)
        
    elif request.method == 'POST':
        serializer = ShipSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

# Statki uzytkownika
@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def player_ship_list_api(request):
    """Pobieranie lub zgłaszanie wlasnego statku gracza na potrzeby floty."""
    if request.method == 'GET':
        # Pobieramy statki zalogowanego uzytkownika
        player_ships = PlayerShip.objects.filter(user=request.user)
        serializer = PlayerShipSerializer(player_ships, many=True)
        return Response(serializer.data)
        
    elif request.method == 'POST':
        serializer = PlayerShipSerializer(data=request.data)
        if serializer.is_valid():
            # Automatycznie przypisujemy zalogowanego uzytkownika jako wlasciciela
            serializer.save(user=request.user)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

# -- Obsluga zapisow--
# Zapisywanie do wydarzenia
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def event_signup_api(request, event_id):
    """
    Zaawansowana logika zapisu gracza na wydarzenie wraz z wyborem roli/statku.
    Zawiera bezpieczne translakcje
    """
    event = get_object_or_404(Event, pk=event_id)
    user = request.user

    # Sprawdzenie, czy gracz już jest zapisany na to wydarzenie
    if SignUp.objects.filter(user=user, event=event).exists():
        return Response({"error": "Jesteś już zapisany na to wydarzenie."}, status=status.HTTP_400_BAD_REQUEST)

    # Sprawdzenie limitu miejsc na wydarzeniu
    current_participants = event.participants.count()
    if current_participants >= event.max_players:
        return Response({"error": "Brak wolnych miejsc na to wydarzenie."}, status=status.HTTP_400_BAD_REQUEST)

    assigned_role = request.data.get('assigned_role', 'passenger')
    player_ship_id = request.data.get('player_ship_id', None)
    player_ship = None

    if player_ship_id:
        player_ship = get_object_or_404(PlayerShip, pk=player_ship_id)

    # Bezpieczna transakcja bazodanowa zapobiegająca race-condition
    with transaction.atomic():
        # Jeśli gracz deklaruje rolę funkcyjną na konkretnym statku floty, sprawdzamy limity załogi statku
        if player_ship and assigned_role in ['pilot', 'gunner', 'engineer']:
            ship_template = player_ship.ship
            current_crew_count = SignUp.objects.filter(player_ship=player_ship, assigned_role=assigned_role).count()
            
            if assigned_role == 'pilot' and current_crew_count >= ship_template.crew_pilot:
                return Response({"error": f"Miejsce pilota na statku {ship_template.name} jest już zajęte!"}, status=status.HTTP_400_BAD_REQUEST)
            elif assigned_role == 'gunner' and current_crew_count >= ship_template.crew_gunner:
                return Response({"error": f"Wszystkie miejsca strzelców na statku {ship_template.name} są już zajęte!"}, status=status.HTTP_400_BAD_REQUEST)
            elif assigned_role == 'engineer' and current_crew_count >= ship_template.crew_engineer:
                return Response({"error": f"Wszystkie miejsca inżynierów na statku {ship_template.name} są już zajęte!"}, status=status.HTTP_400_BAD_REQUEST)

        # Tworzenie zapisu
        signup = SignUp.objects.create(
            user=user,
            event=event,
            player_ship=player_ship,
            assigned_role=assigned_role
        )
        
        serializer = SignUpSerializer(signup)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

# Wypisanie uzytkownika z wydarzenia
@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def event_signout_api(request, event_id):
    """Wypisanie się użytkownika z danego wydarzenia."""
    event = get_object_or_404(Event, pk=event_id)
    signup = SignUp.objects.filter(user=request.user, event=event).first()
    
    if not signup:
        return Response({"error": "Nie byłeś zapisany na to wydarzenie."}, status=status.HTTP_400_BAD_REQUEST)
        
    signup.delete()
    return Response({"message": "Pomyślnie wypisałeś się z wydarzenia."}, status=status.HTTP_200_OK)