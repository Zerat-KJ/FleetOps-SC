from django.db import models
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError


class Tag(models.Model):
    """Tagi/kategorie pozwalające filtrować wydarzenia."""
    name = models.CharField(max_length=50, unique=True, verbose_name="Nazwa tagu")

    class Meta:
        verbose_name = "Tag"
        verbose_name_plural = "Tags"
        ordering = ['name']

    def __str__(self):
        return self.name


class Ship(models.Model):
    """Szablon modelu statku z gry Star Citizen wraz z liczbą miejsc dla załogi."""
    name = models.CharField(max_length=100, unique=True, verbose_name="Nazwa statku/modelu")
    pilot_seats = models.IntegerField(default=1, verbose_name="Miejsca pilotów")
    gunner_seats = models.IntegerField(default=0, verbose_name="Miejsca strzelców")
    engineer_seats = models.IntegerField(default=0, verbose_name="Miejsca inżynierów")
    jump_seats = models.IntegerField(default=0, verbose_name="Miejsca desantu (Jump seats)")
    image = models.ImageField(upload_to='ships/', blank=True, null=True, verbose_name="Zdjęcie statku")

    class Meta:
        verbose_name = "Model statku"
        verbose_name_plural = "Modele statków"
        ordering = ['name']

    @property
    def max_crew(self):
        return self.pilot_seats + self.gunner_seats + self.engineer_seats + self.jump_seats

    def get_seats_for_role(self, role):
        mapping = {
            'PILOT': self.pilot_seats,
            'GUNNER': self.gunner_seats,
            'ENGINEER': self.engineer_seats,
            'TROOP': self.jump_seats,
        }
        return mapping.get(role, 0)

    def __str__(self):
        return f"{self.name} (Załoga: {self.pilot_seats}+{self.gunner_seats}+{self.engineer_seats}+{self.jump_seats})"


class Event(models.Model):
    """Wydarzenie/operacja klanowa, na którą zapisują się gracze."""
    EVENT_TYPES = [
        ('PLANETARY', 'Planetary & Subterranean (FPS)'),
        ('INDUSTRIAL', 'Mining, Salvage & Industrial'),
        ('SPACE', 'Space & Fleet Combat (STS)'),
    ]

    title = models.CharField(max_length=200, verbose_name="Nazwa wydarzenia")
    description = models.TextField(verbose_name="Opis operacji")
    event_type = models.CharField(max_length=20, choices=EVENT_TYPES, default='SPACE', verbose_name="Typ operacji")
    tags = models.ManyToManyField(Tag, blank=True, related_name='events', verbose_name="Tagi")
    date_scheduled = models.DateTimeField(null=True, blank=True, verbose_name="Data i godzina rozpoczęcia")
    min_players = models.IntegerField(default=2, verbose_name="Minimalna liczba graczy")
    max_players = models.IntegerField(default=10, verbose_name="Maksymalna liczba graczy")
    image = models.ImageField(upload_to='events/', blank=True, null=True, verbose_name="Grafika wydarzenia")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Wydarzenie"
        verbose_name_plural = "Wydarzenia"
        ordering = ['date_scheduled', 'title']

    def __str__(self):
        date_str = self.date_scheduled.strftime('%Y-%m-%d %H:%M') if self.date_scheduled else "Brak daty"
        return f"{self.title} ({self.get_event_type_display()}) - {date_str}"
    

class RecommendedShip(models.Model):
    """Zalecane modele i liczba statków potrzebnych do wykonania operacji."""
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name='recommended_ships')
    ship = models.ForeignKey(Ship, on_delete=models.CASCADE, verbose_name="Model statku")
    quantity = models.PositiveIntegerField(default=1, verbose_name="Zalecana ilość")
    note = models.CharField(max_length=100, blank=True, verbose_name="Rola taktyczna (np. Escort, Drop ship)")

    class Meta:
        verbose_name = "Zalecany statek"
        verbose_name_plural = "Zalecane statki"

    def __str__(self):
        note_str = f" ({self.note})" if self.note else ""
        return f"{self.quantity}x {self.ship.name}{note_str}"


class PlayerShip(models.Model):
    """Prywatny statek należący do konkretnego gracza lub statek klanowy w hangarze gildii."""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='hangar', verbose_name="Gracz / Dodający")
    ship = models.ForeignKey(Ship, on_delete=models.CASCADE, verbose_name="Model statku")
    custom_name = models.CharField(max_length=100, blank=True, null=True, verbose_name="Nazwa własna / Kryptonim")
    is_clan_ship = models.BooleanField(default=False, verbose_name="Statek klanowy (zasób gildii)")

    class Meta:
        verbose_name = "Statek w hangarze"
        verbose_name_plural = "Hangar graczy i klanu"

    def clean(self):
        # Prywatny gracz może zadeklarować dany model w swoim hangarze raz; klan może mieć wiele sztuk
        if not self.is_clan_ship and self.user_id:
            qs = PlayerShip.objects.filter(user_id=self.user_id, ship=self.ship, is_clan_ship=False)
            if self.pk:
                qs = qs.exclude(pk=self.pk)
            if qs.exists():
                raise ValidationError("Masz już ten model statku w swoim prywatnym hangarze!")

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        prefix = "[KLANOWY] " if self.is_clan_ship else f"{self.user.username} -> "
        name_str = f" - '{self.custom_name}'" if self.custom_name else ""
        return f"{prefix}{self.ship.name}{name_str}"



class EventShip(models.Model):
    """Konkretna jednostka statku wystawiona do floty w ramach danego wydarzenia."""
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name='fleet', verbose_name="Wydarzenie")
    ship = models.ForeignKey(Ship, on_delete=models.CASCADE, verbose_name="Model statku")
    owner = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True,
        verbose_name="Właściciel (puste = statek klanowy)"
    )
    is_clan_ship = models.BooleanField(default=False, verbose_name="Statek klanowy (wypożyczony)")
    callsign = models.CharField(max_length=50, blank=True, verbose_name="Kryptonim (np. Alpha-1)")

    class Meta:
        verbose_name = "Statek w operacji"
        verbose_name_plural = "Flota w operacji"

    def save(self, *args, **kwargs):
        if self.owner is None:
            self.is_clan_ship = True
        super().save(*args, **kwargs)

    def get_taken_seats(self, role, exclude_signup_pk=None):
        qs = self.crew.filter(role=role)
        if exclude_signup_pk:
            qs = qs.exclude(pk=exclude_signup_pk)
        return qs.count()

    def has_free_seat(self, role, exclude_signup_pk=None):
        max_seats = self.ship.get_seats_for_role(role)
        taken = self.get_taken_seats(role, exclude_signup_pk=exclude_signup_pk)
        return taken < max_seats

    def __str__(self):
        source = "KLANOWY" if self.is_clan_ship or not self.owner else f"Gracz: {self.owner.username}"
        cs = f" [{self.callsign}]" if self.callsign else ""
        return f"{self.ship.name}{cs} ({source}) -> {self.event.title}"


class SignUp(models.Model):
    """Zapis gracza na operację oraz jego przydział do statku i stanowiska."""
    ROLE_CHOICES = [
        ('NONE', '[nie wybrano]'),
        ('PILOT', 'Pilot / Co-Pilot'),
        ('GUNNER', 'Gunner'),
        ('ENGINEER', 'Engineer'),
        ('TROOP', 'FPS / Jump Seat Crew'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='signups', verbose_name="Gracz")
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name='attendees', verbose_name="Wydarzenie")
    assigned_ship = models.ForeignKey(
        EventShip, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='crew', verbose_name="Przydzielony statek"
    )
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='NONE', verbose_name="Rola na statku")
    signed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Zapisany użytkownik"
        verbose_name_plural = "Zapisani użytkownicy"
        unique_together = ('user', 'event')

    def clean(self):
        if not self.pk:
            current_signups = SignUp.objects.filter(event=self.event).count()
            if current_signups >= self.event.max_players:
                raise ValidationError(f"Limit miejsc ({self.event.max_players}) na to wydarzenie został wyczerpany!")

        if self.assigned_ship and self.assigned_ship.event != self.event:
            raise ValidationError("Wybrany statek nie należy do floty tego wydarzenia!")

        if self.role != 'NONE' and not self.assigned_ship:
            raise ValidationError("Aby wybrać rolę (Pilot/Gunner/itd.), gracz musi być najpierw przypisany do statku.")

        if self.assigned_ship and self.role != 'NONE':
            if not self.assigned_ship.has_free_seat(self.role, exclude_signup_pk=self.pk):
                max_s = self.assigned_ship.ship.get_seats_for_role(self.role)
                raise ValidationError(
                    f"Brak wolnych miejsc dla roli '{self.get_role_display()}' na statku {self.assigned_ship.ship.name} (limit: {max_s})."
                )

    def save(self, *args, **kwargs):
        if self.pk:
            old = SignUp.objects.filter(pk=self.pk).first()
            if old and old.event_id != self.event_id:
                self.assigned_ship = None
                self.role = 'NONE'
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        ship_name = self.assigned_ship.ship.name if self.assigned_ship else "[nie wybrano]"
        return f"{self.user.username} | {self.event.title} | Statek: {ship_name} | Rola: {self.get_role_display()}"
