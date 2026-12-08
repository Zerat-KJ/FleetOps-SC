from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth import login
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.models import User
from django.contrib import messages
from django.core.exceptions import ValidationError
from .models import Event, Ship, Tag, PlayerShip, EventShip, SignUp, RecommendedShip
from .forms import EventCreateForm, PlayerShipForm, EventShipAddForm


def is_admin(user):
    return user.is_authenticated and user.is_staff


# --- WIDOKI OGÓLNE (WYDARZENIA I STATKI) ---

def event_list_web(request):
    events = Event.objects.prefetch_related('tags', 'attendees').all()
    selected_tag = request.GET.get('tag')
    if selected_tag:
        events = events.filter(tags__name=selected_tag)
    tags = Tag.objects.all()
    return render(request, 'fleet_app/event_list.html', {
        'events': events,
        'tags': tags,
        'selected_tag': selected_tag,
    })


def event_detail_web(request, pk):
    event = get_object_or_404(Event, pk=pk)
    signups = event.attendees.select_related('user', 'assigned_ship', 'assigned_ship__ship').all()
    fleet = event.fleet.select_related('ship', 'owner').prefetch_related('crew__user').all()
    user_signup = None
    user_hangar = PlayerShip.objects.none()
    if request.user.is_authenticated:
        user_signup = signups.filter(user=request.user).first()
        user_hangar = (
            PlayerShip.objects.filter(user=request.user, is_clan_ship=False).select_related('ship')
            | PlayerShip.objects.filter(is_clan_ship=True).select_related('ship')
        ).distinct()

    return render(request, 'fleet_app/event_detail.html', {
        'event': event,
        'signups': signups,
        'fleet': fleet,
        'user_signup': user_signup,
        'user_hangar': user_hangar,
        'role_choices': SignUp.ROLE_CHOICES,
    })



def ship_list_web(request):
    ships = Ship.objects.all()
    return render(request, 'fleet_app/ship_list.html', {'ships': ships})


# --- REJESTRACJA I PANEL GRACZA ---

def register_web(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, "Konto utworzone! Witamy we flocie.")
            return redirect('my-hangar')
    else:
        form = UserCreationForm()
    return render(request, 'fleet_app/register.html', {'form': form})


@login_required
@login_required
def my_hangar_web(request):
    if request.method == 'POST':
        form = PlayerShipForm(request.POST)
        if not request.user.is_staff:
            form.fields.pop('is_clan_ship', None)
        if form.is_valid():
            ps = form.save(commit=False)
            ps.user = request.user
            if not request.user.is_staff:
                ps.is_clan_ship = False
            try:
                ps.save()
                label = "floty klanowej" if ps.is_clan_ship else "Twojego hangaru"
                messages.success(request, f"Dodano statek {ps.ship.name} do {label}.")
                return redirect('my-hangar')
            except ValidationError as e:
                messages.error(request, "; ".join(e.messages))
    else:
        form = PlayerShipForm()
        if not request.user.is_staff:
            form.fields.pop('is_clan_ship', None)

    hangar = PlayerShip.objects.filter(user=request.user, is_clan_ship=False).select_related('ship')
    clan_hangar = PlayerShip.objects.filter(is_clan_ship=True).select_related('ship')
    my_signups = SignUp.objects.filter(user=request.user).select_related(
        'event', 'assigned_ship', 'assigned_ship__ship'
    )
    return render(request, 'fleet_app/my_hangar.html', {
        'form': form,
        'hangar': hangar,
        'clan_hangar': clan_hangar,
        'my_signups': my_signups,
        'role_choices': SignUp.ROLE_CHOICES,
    })



@login_required
def join_event_web(request, pk):
    event = get_object_or_404(Event, pk=pk)
    if SignUp.objects.filter(user=request.user, event=event).exists():
        messages.warning(request, "Jesteś już zapisany na to wydarzenie.")
        return redirect('event-detail-web', pk=pk)

    try:
        SignUp.objects.create(user=request.user, event=event, assigned_ship=None, role='NONE')
        messages.success(request, f"Zapisano na operację {event.title}! Trafiłeś do puli graczy ([nie wybrano] statku/roli).")
    except ValidationError as e:
        messages.error(request, "; ".join(e.messages))

    return redirect('event-detail-web', pk=pk)


@login_required
def leave_event_web(request, pk):
    event = get_object_or_404(Event, pk=pk)
    signup = SignUp.objects.filter(user=request.user, event=event).first()
    if signup:
        signup.delete()
        messages.info(request, f"Wypisano z operacji {event.title}.")
    return redirect('event-detail-web', pk=pk)


@login_required
def change_own_role_web(request, signup_id):
    """Pozwala graczowi zmienić własną rolę na przypisanym statku (z blokadą zajętych miejsc)."""
    signup = get_object_or_404(SignUp, pk=signup_id, user=request.user)
    if request.method == 'POST':
        new_role = request.POST.get('role')
        ship_id = request.POST.get('assigned_ship')

        if ship_id == "":
            signup.assigned_ship = None
            signup.role = 'NONE'
        else:
            if ship_id:
                signup.assigned_ship = get_object_or_404(EventShip, pk=ship_id, event=signup.event)
            signup.role = new_role

        try:
            signup.save()
            messages.success(request, f"Zaktualizowano Twoją pozycję: {signup.get_role_display()}.")
        except ValidationError as e:
            messages.error(request, "; ".join(e.messages))

    return redirect(request.META.get('HTTP_REFERER', 'my-hangar'))

@login_required
def deploy_own_ship_web(request, pk):
    """Pozwala zapisanemu graczowi wystawić własny statek z hangaru do floty wydarzenia."""
    event = get_object_or_404(Event, pk=pk)
    signup = SignUp.objects.filter(user=request.user, event=event).first()

    if not signup:
        messages.error(request, "Najpierw zapisz się na tę operację, aby wystawić statek.")
        return redirect('event-detail-web', pk=pk)

    if request.method == 'POST':
        player_ship_id = request.POST.get('player_ship_id')
        player_ship = get_object_or_404(PlayerShip, pk=player_ship_id)

        if not player_ship.is_clan_ship and player_ship.user != request.user:
            messages.error(request, "Nie możesz wystawić cudzego prywatnego statku!")
            return redirect('event-detail-web', pk=pk)

        callsign = player_ship.custom_name or (
            f"CLAN-{player_ship.ship.name[:4].upper()}" if player_ship.is_clan_ship else f"{request.user.username[:6].upper()}-1"
        )
        event_ship = EventShip.objects.create(
            event=event,
            ship=player_ship.ship,
            owner=None if player_ship.is_clan_ship else request.user,
            is_clan_ship=player_ship.is_clan_ship,
            callsign=callsign
        )

        if not signup.assigned_ship and event_ship.has_free_seat('PILOT'):
            signup.assigned_ship = event_ship
            signup.role = 'PILOT'
            signup.save()

        messages.success(request, f"Wystawiono statek {player_ship.ship.name} do floty operacji!")

    return redirect('event-detail-web', pk=pk)


# --- WIDOKI ADMINA (ZARZĄDZANIE OPERACJAMI, TRANSFERY, FLOTA) ---

@user_passes_test(is_admin)
def admin_create_event_web(request):
    if request.method == 'POST':
        form = EventCreateForm(request.POST, request.FILES)
        if form.is_valid():
            event = form.save()
            # Obsługa nowych tagów wpisanych po przecinku
            raw_new_tags = form.cleaned_data.get('new_tags', '')
            if raw_new_tags:
                for t_name in [t.strip() for t in raw_new_tags.split(',') if t.strip()]:
                    tag_obj, _ = Tag.objects.get_or_create(name=t_name)
                    event.tags.add(tag_obj)

            # Dodanie zalecanego statku jeśli podano
            rec_ship = form.cleaned_data.get('recommended_ship')
            if rec_ship:
                RecommendedShip.objects.create(
                    event=event,
                    ship=rec_ship,
                    quantity=form.cleaned_data.get('recommended_qty') or 1,
                    note=form.cleaned_data.get('recommended_note') or ''
                )
            messages.success(request, f"Utworzono nowe wydarzenie: {event.title}")
            return redirect('event-detail-web', pk=event.pk)
    else:
        form = EventCreateForm()
    return render(request, 'fleet_app/admin_create_event.html', {'form': form})


@user_passes_test(is_admin)
def admin_transfer_events_web(request):
    """Widok Admina: transfery graczy między eventami oraz przydzielanie nieprzydzielonych graczy."""
    if request.method == 'POST':
        action = request.POST.get('action', 'transfer')
        target_event_id = request.POST.get('target_event_id')

        # 1. Przypisanie wcześniej nieprzydzielonego gracza do wydarzenia
        if action == 'assign_unassigned':
            user_id = request.POST.get('user_id')
            target_user = get_object_or_404(User, pk=user_id)
            target_event = get_object_or_404(Event, pk=target_event_id)
            try:
                SignUp.objects.create(user=target_user, event=target_event, assigned_ship=None, role='NONE')
                messages.success(
                    request,
                    f"Przydzielono gracza {target_user.username} do '{target_event.title}' (Statek i rola: [nie wybrano])."
                )
            except ValidationError as e:
                messages.error(request, "; ".join(e.messages))
            return redirect('admin-transfer-events')

        # 2. Transfer istniejącego zapisu na inne wydarzenie (lub wypisanie do [nie przydzielony])
        signup_id = request.POST.get('signup_id')
        signup = get_object_or_404(SignUp, pk=signup_id)

        if target_event_id == "":
            uname = signup.user.username
            ev_title = signup.event.title
            signup.delete()
            messages.info(request, f"Wypisano {uname} z '{ev_title}' (status: [nie przydzielony]).")
            return redirect('admin-transfer-events')

        target_event = get_object_or_404(Event, pk=target_event_id)
        if signup.event_id == target_event.id:
            messages.warning(request, "Gracz jest już zapisany na to wydarzenie.")
        elif SignUp.objects.filter(user=signup.user, event=target_event).exists():
            messages.error(request, f"Gracz {signup.user.username} jest już zapisany na {target_event.title}!")
        else:
            signup.event = target_event
            signup.assigned_ship = None
            signup.role = 'NONE'
            try:
                signup.save()
                messages.success(
                    request,
                    f"Przeniesiono {signup.user.username} do '{target_event.title}' (Statek i rola: [nie wybrano])."
                )
            except ValidationError as e:
                messages.error(request, "; ".join(e.messages))

        return redirect('admin-transfer-events')

    events = Event.objects.all()
    all_signups = SignUp.objects.select_related('user', 'event', 'assigned_ship__ship').order_by('event__title', 'user__username')
    assigned_user_ids = SignUp.objects.values_list('user_id', flat=True)
    unassigned_users = User.objects.exclude(id__in=assigned_user_ids).order_by('username')

    return render(request, 'fleet_app/admin_transfer_events.html', {
        'events': events,
        'all_signups': all_signups,
        'unassigned_users': unassigned_users,
    })



@user_passes_test(is_admin)
def admin_fleet_board_web(request, pk):
    """Osobny widok Admina do przydzielania graczy z puli wydarzenia na statki i role + statki klanowe."""
    event = get_object_or_404(Event, pk=pk)

    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'add_ship':
            ship_form = EventShipAddForm(request.POST)
            if ship_form.is_valid():
                ev_ship = ship_form.save(commit=False)
                ev_ship.event = event
                ev_ship.save()
                messages.success(request, f"Dodano statek {ev_ship.ship.name} do floty operacji.")
                return redirect('admin-fleet-board', pk=pk)

        elif action == 'assign_crew':
            signup_id = request.POST.get('signup_id')
            ship_id = request.POST.get('assigned_ship')
            role = request.POST.get('role', 'NONE')

            signup = get_object_or_404(SignUp, pk=signup_id, event=event)
            signup.assigned_ship = get_object_or_404(EventShip, pk=ship_id, event=event) if ship_id else None
            signup.role = role if ship_id else 'NONE'

            try:
                signup.save()
                messages.success(request, f"Zaktualizowano przydział dla {signup.user.username}.")
            except ValidationError as e:
                messages.error(request, "; ".join(e.messages))

            return redirect('admin-fleet-board', pk=pk)

    ship_form = EventShipAddForm()
    signups = event.attendees.select_related('user', 'assigned_ship', 'assigned_ship__ship').all()
    fleet = event.fleet.select_related('ship', 'owner').prefetch_related('crew__user').all()
    all_events = Event.objects.all()

    return render(request, 'fleet_app/admin_fleet_board.html', {
        'event': event,
        'all_events': all_events,
        'signups': signups,
        'fleet': fleet,
        'ship_form': ship_form,
        'role_choices': SignUp.ROLE_CHOICES,
})
