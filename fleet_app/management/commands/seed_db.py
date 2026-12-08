import random
from datetime import timedelta
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from django.utils import timezone
from faker import Faker
from fleet_app.models import (
    Tag, Ship, Event, RecommendedShip, PlayerShip, EventShip, SignUp
)


class Command(BaseCommand):
    help = "Wypełnia bazę danymi Star Citizen (statki, 10 operacji, fake userzy + konto testowe)"

    def handle(self, *args, **options):
        fake = Faker()
        self.stdout.write("Czyszczenie starych danych...")
        SignUp.objects.all().delete()
        EventShip.objects.all().delete()
        RecommendedShip.objects.all().delete()
        PlayerShip.objects.all().delete()
        Event.objects.all().delete()
        Ship.objects.all().delete()
        Tag.objects.all().delete()
        User.objects.filter(is_superuser=False).delete()

        # Tworzenie konta testowego oraz fake userów
        ### username commander_test
        ### StarCitizen2026!
        ###
        test_user, _ = User.objects.get_or_create(
            username='commander_test',
            defaults={'email': 'commander@starcitizen.local'}
        )
        test_user.set_password('StarCitizen2026!')
        test_user.save()

        fake_users = []
        for i in range(1, 19):
            uname = f"{fake.user_name()}_{i}"
            u = User.objects.create_user(
                username=uname,
                email=f"{uname}@starcitizen.local",
                password="Password123!"
            )
            fake_users.append(u)

        # Dane statkow (Pilot, Gunner, Engineer, Jump seats, ścieżka obrazka)
        ships_data = [
            ("Drake Ironclad", 2, 6, 3, 34, "ships/Ironclad.jpg"),
            ("ATLS IKTI", 1, 0, 0, 0, "ships/ATLS_IKTI.jpg"),
            ("Esperia Prowler", 1, 0, 1, 16, "ships/Prowler.jpg"),
            ("MISC Hull B", 1, 1, 1, 0, "ships/Hull_B.jpg"),
            ("Drake Vulture", 1, 0, 0, 0, "ships/Vulture.jpg"),
            ("Aegis Reclaimer", 2, 2, 2, 0, "ships/Reclaimer.jpg"),
            ("MISC Prospector", 1, 0, 0, 0, "ships/Prospector.jpg"),
            ("Argo MOLE", 1, 3, 1, 0, "ships/MOLE.jpg"),
            ("Anvil Hornet", 1, 0, 0, 0, "ships/Hornet.jpg"),
            ("Drake Buccaneer", 1, 0, 0, 0, "ships/Buccaneer.jpg"),
            ("MISC Guardian", 1, 0, 0, 0, "ships/Guardian.jpg"),
            ("Anvil Gladiator", 1, 1, 0, 0, "ships/Gladiator.jpg"),
            ("Aegis Retaliator", 1, 6, 0, 0, "ships/Retaliator.jpg"),
            ("RSI Perseus", 1, 4, 2, 0, "ships/Perseus.jpg"),
            ("Anvil Paladin", 2, 2, 0, 0, "ships/Paladin.jpg"),
        ]

        ships = {}
        for name, p, g, e, j, img_path in ships_data:
            ship = Ship.objects.create(
                name=name,
                pilot_seats=p,
                gunner_seats=g,
                engineer_seats=e,
                jump_seats=j,
                image=img_path
            )
            ships[name] = ship

        ship_list = list(ships.values())
        for u in fake_users:
            if random.random() < 0.65:
                owned = random.sample(ship_list, k=random.randint(1, 2))
                for s in owned:
                    PlayerShip.objects.create(
                        user=u,
                        ship=s,
                        custom_name=f"UEES {fake.word().capitalize()}"
                    )

        PlayerShip.objects.create(user=test_user, ship=ships["Anvil Hornet"], custom_name="Red Arrow")
        PlayerShip.objects.create(user=test_user, ship=ships["Esperia Prowler"], custom_name="Nighthawk")

        # 3. Tworzenie 10 wydarzeń z dokumentacji użytkownika
        events_data = [
            {
                "title": "Siege of Orison",
                "type": "PLANETARY",
                "desc": "An assault taking place across the cloud platforms of Crusader. Players deploy via shuttle or air drop to clear out Nine Tails forces.",
                "tags": ["fps combat", "planetary"],
                "min_p": 2, "max_p": 45,
                "img": "events/SiegeOfOrison.jpg",
                "rec": [("Esperia Prowler", 1, "Min: Drop ship"), ("Drake Ironclad", 1, "Max: Troop drop")]
            },
            {
                "title": "Onyx Facilities",
                "type": "PLANETARY",
                "desc": "Deep, multi-level subterranean facility raids, mutated creatures, radiation zones, culminating in Yormandi boss fight under a radiation storm.",
                "tags": ["fps combat", "planetary"],
                "min_p": 2, "max_p": 18,
                "img": "events/OnyxFacilities.jpg",
                "rec": [("Esperia Prowler", 1, "Minimal squad"), ("ATLS IKTI", 2, "Max support")]
            },
            {
                "title": "JumpTown",
                "type": "PLANETARY",
                "desc": "Raid an outpost full of contraband cargo. Players must physically hold the interior of the facility and wait for contraband to be loaded before other groups arrive.",
                "tags": ["fps combat", "ship-to-ship", "planetary"],
                "min_p": 4, "max_p": 51,
                "img": "events/JumpTown.jpg",
                "rec": [("Esperia Prowler", 1, "Troops"), ("MISC Hull B", 1, "Cargo"), ("Drake Ironclad", 1, "Max Cargo/Troops"), ("Anvil Hornet", 2, "Escort")]
            },
            {
                "title": "Align and Mine",
                "type": "INDUSTRIAL",
                "desc": "Recover experimental power generators to operate an orbital laser cannon and mine out the underground deposit.",
                "tags": ["fps combat", "mining", "space-station"],
                "min_p": 2, "max_p": 9,
                "img": "events/AlignAndMine.jpg",
                "rec": [("MISC Prospector", 1, "Min Mining"), ("Anvil Hornet", 1, "Defense"), ("Argo MOLE", 1, "Max Mining")]
            },
            {
                "title": "Reco Betaglia",
                "type": "INDUSTRIAL",
                "desc": "Help the residents of Levski station. Including FPS boarding, industrial mining facilities and gathering resources.",
                "tags": ["fps combat", "mining", "salvage", "ship-to-ship", "space", "cargo"],
                "min_p": 4, "max_p": 50,
                "img": "events/RecoBetaglia.jpg",
                "rec": [("Drake Vulture", 1, "Salvage"), ("MISC Hull B", 1, "Cargo"), ("Aegis Reclaimer", 1, "Max Salvage"), ("RSI Perseus", 2, "Protection")]
            },
            {
                "title": "Rock Breaker",
                "type": "INDUSTRIAL",
                "desc": "Reactivate an abandoned space station to crack open a huge asteroid and mine it out from the inside.",
                "tags": ["fps combat", "mining", "space"],
                "min_p": 2, "max_p": 9,
                "img": "events/RockBreaker.jpg",
                "rec": [("MISC Prospector", 1, "Mining"), ("Drake Buccaneer", 1, "Escort"), ("Argo MOLE", 1, "Max Mining"), ("Anvil Paladin", 1, "Gunship")]
            },
            {
                "title": "RSI Discovery Month",
                "type": "INDUSTRIAL",
                "desc": "Orison asks for help to recover after the siege from Pirate Syndicate.",
                "tags": ["fps combat", "cargo", "mining", "planetary", "space"],
                "min_p": 3, "max_p": 52,
                "img": "events/RSIDiscoveryMonth.jpg",
                "rec": [("MISC Prospector", 1, "Mining"), ("MISC Hull B", 1, "Cargo"), ("Drake Ironclad", 1, "Max Haul"), ("Argo MOLE", 1, "Heavy Mining")]
            },
            {
                "title": "XenoThreat",
                "type": "SPACE",
                "desc": "A pirate syndicate is attacking cargo convoys. Players must protect the convoys, and culminate in locating and destroying commandeered military frigates and destroyers.",
                "tags": ["ship-to-ship", "space", "salvage"],
                "min_p": 5, "max_p": 24,
                "img": "events/XenoThreat.jpg",
                "rec": [("Drake Vulture", 1, "Salvage"), ("Anvil Hornet", 4, "Combat"), ("Aegis Reclaimer", 1, "Max Salvage"), ("RSI Perseus", 2, "Anti-Capital"), ("Aegis Retaliator", 2, "Bombers")]
            },
            {
                "title": "Nine Tails Lockdown",
                "type": "SPACE",
                "desc": "A pirate syndicate is blocking all access to a major station. Players may help the station by defeating pirates and delivering med supplies.",
                "tags": ["ship-to-ship", "salvage", "cargo", "space", "capital-ship"],
                "min_p": 4, "max_p": 33,
                "img": "events/NineTailsLockdown.jpg",
                "rec": [("MISC Hull B", 1, "Supplies"), ("Anvil Hornet", 3, "Combat"), ("Drake Ironclad", 1, "Blockade Runner"), ("RSI Perseus", 1, "Gunship")]
            },
            {
                "title": "Shattered Blade Asteroid Base Assault",
                "type": "SPACE",
                "desc": "Joint operations of small strikecraft, bombers, capital ships and strike team assault on a space station to rescue hostages and stolen equipment.",
                "tags": ["fps combat", "ship-to-ship", "salvage", "cargo", "space", "capital-ship"],
                "min_p": 9, "max_p": 73,
                "img": "events/ShatteredBlade.jpg",
                "rec": [("Esperia Prowler", 1, "Strike"), ("RSI Perseus", 2, "Capital"), ("Aegis Retaliator", 2, "Bombers"), ("Anvil Hornet", 4, "Fighters")]
            },
        ]
        now = timezone.now()
        created_events = []
        for idx, ev in enumerate(events_data):
            event_obj = Event.objects.create(
                title=ev["title"],
                description=ev["desc"],
                event_type=ev["type"],
                date_scheduled=now + timedelta(days=idx + 1, hours=19),
                min_players=ev["min_p"],
                max_players=ev["max_p"],
                image=ev["img"]
            )
            for tag_name in ev["tags"]:
                tag_obj, _ = Tag.objects.get_or_create(name=tag_name)
                event_obj.tags.add(tag_obj)

            for ship_name, qty, note in ev["rec"]:
                RecommendedShip.objects.create(
                    event=event_obj,
                    ship=ships[ship_name],
                    quantity=qty,
                    note=note
                )
            created_events.append(event_obj)

        # 4. Zapisanie fake userów na wybrane wydarzenia + dołączenie statków
        xeno_event = Event.objects.get(title="XenoThreat")
        EventShip.objects.create(
            event=xeno_event, ship=ships["RSI Perseus"], is_clan_ship=True, callsign="CLAN-PERSEUS-1"
        )

        for i, u in enumerate(fake_users[:12]):
            target_ev = created_events[i % len(created_events)]
            signup = SignUp.objects.create(user=u, event=target_ev, role='NONE')

            user_ship = u.hangar.first()
            if user_ship:
                ev_ship = EventShip.objects.create(
                    event=target_ev,
                    ship=user_ship.ship,
                    owner=u,
                    callsign=f"{u.username[:6].upper()}-1"
                )
                signup.assigned_ship = ev_ship
                signup.role = 'PILOT'
                signup.save()

        self.stdout.write(self.style.SUCCESS("Baza została wypełniona!"))
        self.stdout.write(self.style.WARNING("Konto testowe -> Login: commander_test | Hasło: StarCitizen2026!"))
