from django import forms
from .models import Event, Tag, Ship, PlayerShip, EventShip

# Admin - new event
class EventCreateForm(forms.ModelForm):
    new_tags = forms.CharField(
        required=False,
        label="Nowe tagi (oddzielone przecinkami)",
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'np. stealth, capital-ship, blockade'})
    )
    recommended_ship = forms.ModelChoiceField(
        queryset=Ship.objects.all(),
        required=False,
        label="Zalecany statek (opcjonalnie)",
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    recommended_qty = forms.IntegerField(
        min_value=1,
        initial=1,
        required=False,
        label="Zalecana ilość",
        widget=forms.NumberInput(attrs={'class': 'form-control'})
    )
    recommended_note = forms.CharField(
        required=False,
        label="Rola zalecanego statku (np. Escort)",
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )

    # All the fields
    class Meta:
        model = Event
        fields = ['title', 'event_type', 'description', 'date_scheduled', 'min_players', 'max_players', 'tags', 'image']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'event_type': forms.Select(attrs={'class': 'form-select'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'date_scheduled': forms.DateTimeInput(attrs={'class': 'form-control', 'type': 'datetime-local'}),
            'min_players': forms.NumberInput(attrs={'class': 'form-control'}),
            'max_players': forms.NumberInput(attrs={'class': 'form-control'}),
            'tags': forms.SelectMultiple(attrs={'class': 'form-select', 'size': 5}),
            'image': forms.ClearableFileInput(attrs={'class': 'form-control'}),
        }

# Player ship - optional
class PlayerShipForm(forms.ModelForm):
    class Meta:
        model = PlayerShip
        fields = ['ship', 'custom_name', 'is_clan_ship']
        widgets = {
            'ship': forms.Select(attrs={'class': 'form-select'}),
            'custom_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'np. UEES Vanguard / CLAN-01'}),
            'is_clan_ship': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


# Dla admina - przydzial statku od gracza, lub wyporzyczyc klanowy
class EventShipAddForm(forms.ModelForm):
    class Meta:
        model = EventShip
        fields = ['ship', 'owner', 'is_clan_ship', 'callsign']
        widgets = {
            'ship': forms.Select(attrs={'class': 'form-select'}),
            'owner': forms.Select(attrs={'class': 'form-select'}),
            'is_clan_ship': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'callsign': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'np. CLAN-ALPHA-1'}),
        }