from django.test import TestCase
from django.urls import reverse
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from .models import Tag, Ship, Event, EventShip, SignUp, PlayerShip

class FleetOpsModelAndViewsTest(TestCase):
    """Testy jednostkowe modeli, walidacji miejsc, hangaru klanowego oraz widoków."""

    def setUp(self):
        self.user1 = User.objects.create_user(username='pilot_one', password='Password123!')
        self.user2 = User.objects.create_user(username='pilot_two', password='Password123!')
        self.admin = User.objects.create_superuser(username='admin_test', email='a@b.pl', password='Password123!')

        self.tag = Tag.objects.create(name='ship-to-ship')
        self.hornet = Ship.objects.create(
            name='Anvil Hornet',
            pilot_seats=1,
            gunner_seats=0,
            engineer_seats=0,
            jump_seats=0
        )
        self.event = Event.objects.create(
            title='XenoThreat Test',
            description='Opis testowy operacji.',
            event_type='SPACE',
            min_players=2,
            max_players=10
        )
        self.event.tags.add(self.tag)

        self.event_ship = EventShip.objects.create(
            event=self.event,
            ship=self.hornet,
            is_clan_ship=True,
            callsign='ALPHA-1'
        )

    def test_ship_max_crew_property(self):
        """Sprawdza poprawne wyliczanie łącznej załogi statku."""
        self.assertEqual(self.hornet.max_crew, 1)

    def test_prevent_duplicate_seat_occupation(self):
        """Sprawdza blokadę zajmowania już zajętego miejsca pilota na statku."""
        SignUp.objects.create(
            user=self.user1,
            event=self.event,
            assigned_ship=self.event_ship,
            role='PILOT'
        )
        with self.assertRaises(ValidationError):
            SignUp.objects.create(
                user=self.user2,
                event=self.event,
                assigned_ship=self.event_ship,
                role='PILOT'
            )

    def test_transfer_resets_ship_and_role(self):
        """Sprawdza, czy przeniesienie gracza na inne wydarzenie resetuje statek i rolę do [nie wybrano]."""
        event2 = Event.objects.create(
            title='JumpTown Test',
            description='Druga operacja.',
            event_type='PLANETARY',
            min_players=2,
            max_players=20
        )
        signup = SignUp.objects.create(
            user=self.user1,
            event=self.event,
            assigned_ship=self.event_ship,
            role='PILOT'
        )
        signup.event = event2
        signup.save()

        self.assertIsNone(signup.assigned_ship)
        self.assertEqual(signup.role, 'NONE')

    def test_clan_ship_allows_multiple_copies_unlike_private_ship(self):
        """Sprawdza, że klan może dodać wiele sztuk tego samego statku, a prywatny gracz tylko jedną."""
        PlayerShip.objects.create(user=self.user1, ship=self.hornet, is_clan_ship=False)
        with self.assertRaises(ValidationError):
            PlayerShip.objects.create(user=self.user1, ship=self.hornet, is_clan_ship=False)

        clan1 = PlayerShip.objects.create(user=self.admin, ship=self.hornet, is_clan_ship=True, custom_name='CLAN-1')
        clan2 = PlayerShip.objects.create(user=self.admin, ship=self.hornet, is_clan_ship=True, custom_name='CLAN-2')
        self.assertEqual(PlayerShip.objects.filter(is_clan_ship=True).count(), 2)

    def test_deploy_own_ship_to_event_and_auto_assign_pilot(self):
        """Sprawdza wystawienie statku z hangaru na operację i automatyczne objęcie stanowiska pilota."""
        ps = PlayerShip.objects.create(user=self.user1, ship=self.hornet, custom_name='Viper-1')
        self.client.login(username='pilot_one', password='Password123!')

        self.client.get(reverse('join-event-web', args=[self.event.pk]))
        self.client.post(reverse('deploy-own-ship', args=[self.event.pk]), {'player_ship_id': ps.pk})

        signup = SignUp.objects.get(user=self.user1, event=self.event)
        self.assertIsNotNone(signup.assigned_ship)
        self.assertEqual(signup.role, 'PILOT')

    def test_public_views_return_200(self):
        """Sprawdza, czy główne widoki publiczne zwracają kod HTTP 200."""
        resp_events = self.client.get(reverse('event-list-web'))
        resp_detail = self.client.get(reverse('event-detail-web', args=[self.event.pk]))
        resp_ships = self.client.get(reverse('ship-list-web'))

        self.assertEqual(resp_events.status_code, 200)
        self.assertEqual(resp_detail.status_code, 200)
        self.assertEqual(resp_ships.status_code, 200)

    def test_hangar_requires_login(self):
        """Sprawdza zabezpieczenie panelu gracza przed niezalogowanym użytkownikiem."""
        resp = self.client.get(reverse('my-hangar'))
        self.assertEqual(resp.status_code, 302)
