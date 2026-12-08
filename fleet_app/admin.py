from django.contrib import admin
from django.utils.html import format_html
from .models import Tag, Ship, Event, RecommendedShip, PlayerShip, EventShip, SignUp
from django.contrib.auth.models import User
from django.db.models import Count

# Nowy tag
@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    list_display = ('name',)
    search_fields = ('name',)
    actions = ['delete_selected_tags']

    def changelist_view(self, request, extra_context=None):
        extra_context = extra_context or {}
        extra_context['title'] = "Lista tagów"
        return super().changelist_view(request, extra_context=extra_context)

    def get_actions(self, request):
        actions = super().get_actions(request)
        if 'delete_selected' in actions:
            del actions['delete_selected']
        return actions

    @admin.action(description="Delete selected Tag")
    def delete_selected_tags(self, request, queryset):
        count = queryset.count()
        queryset.delete()
        self.message_user(request, f"Usunięto {count} tag(ów).")



#Lista statkow
@admin.register(Ship)
class ShipAdmin(admin.ModelAdmin):
    list_display = ('name', 'pilot_seats', 'gunner_seats', 'engineer_seats', 'jump_seats', 'max_crew', 'has_image')
    search_fields = ('name',)
    list_filter = ('pilot_seats', 'gunner_seats')
    actions = ['delete_selected_ships']

    def changelist_view(self, request, extra_context=None):
        extra_context = extra_context or {}
        extra_context['title'] = "Lista statków"
        return super().changelist_view(request, extra_context=extra_context)

    def get_actions(self, request):
        actions = super().get_actions(request)
        if 'delete_selected' in actions:
            del actions['delete_selected']
        return actions

    @admin.action(description="Delete selected ship")
    def delete_selected_ships(self, request, queryset):
        count = queryset.count()
        queryset.delete()
        self.message_user(request, f"Usunięto {count} model(i) statków.")

    @admin.display(boolean=True, description="Obrazek")
    def has_image(self, obj):
        return bool(obj.image)

# Zalecane statki do wydarzenia     
class RecommendedShipInline(admin.TabularInline):
    model = RecommendedShip
    extra = 1

# Edycja zalecanych statkow z wydarzenia
class EventShipInline(admin.TabularInline):
    model = EventShip
    extra = 1
    fields = ('ship', 'owner', 'is_clan_ship', 'callsign')

# Zapisanie gracza na wydarzenie
class SignUpInline(admin.TabularInline):
    model = SignUp
    extra = 0
    fields = ('user', 'assigned_ship', 'role', 'signed_at')
    readonly_fields = ('signed_at',)

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "assigned_ship" and getattr(request, '_obj_', None) is not None:
            kwargs["queryset"] = EventShip.objects.filter(event=request._obj_)
        return super().formfield_for_foreignkey(db_field, request, **kwargs)

# Wydarzenie do zapisywania graczy
@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ('title', 'event_type', 'date_scheduled', 'crew_status', 'display_tags')
    list_filter = ('event_type', 'tags', 'date_scheduled')
    search_fields = ('title', 'description')
    filter_horizontal = ('tags',)
    inlines = [RecommendedShipInline, EventShipInline, SignUpInline]
    actions = ['delete_selected_events']

    def changelist_view(self, request, extra_context=None):
        extra_context = extra_context or {}
        extra_context['title'] = "Lista wydarzeń"
        return super().changelist_view(request, extra_context=extra_context)

    def get_actions(self, request):
        actions = super().get_actions(request)
        if 'delete_selected' in actions:
            del actions['delete_selected']
        return actions

    @admin.action(description="Delete selected event")
    def delete_selected_events(self, request, queryset):
        count = queryset.count()
        queryset.delete()
        self.message_user(request, f"Usunięto {count} wydarzeń.")

    def get_form(self, request, obj=None, **kwargs):
        request._obj_ = obj
        return super().get_form(request, obj, **kwargs)

    @admin.display(description="Zapisani (Min/Max)")
    def crew_status(self, obj):
        count = obj.attendees.count()
        color = "green" if count >= obj.min_players else "orange"
        return format_html('<b style="color:{};">{}</b> / {} (min. {})', color, count, obj.max_players, obj.min_players)

    @admin.display(description="Tagi")
    def display_tags(self, obj):
        return ", ".join(t.name for t in obj.tags.all())

# Dodanie staku
@admin.register(PlayerShip)
class PlayerShipAdmin(admin.ModelAdmin):
    list_display = ('user', 'ship', 'custom_name', 'is_clan_ship')
    list_filter = ('is_clan_ship', 'ship')
    search_fields = ('user__username', 'ship__name', 'custom_name')


@admin.register(EventShip)
class EventShipAdmin(admin.ModelAdmin):
    list_display = ('ship', 'event', 'owner', 'is_clan_ship', 'callsign', 'crew_fill')
    list_filter = ('event', 'is_clan_ship', 'ship')
    search_fields = ('ship__name', 'owner__username', 'callsign')

    @admin.display(description="Obsada")
    def crew_fill(self, obj):
        return f"{obj.crew.count()} / {obj.ship.max_crew}"


@admin.register(SignUp)
class SignUpAdmin(admin.ModelAdmin):
    list_display = ('user', 'event_with_marker', 'assigned_ship', 'role', 'signed_at')
    list_display_links = ('user',)
    list_filter = ('event', 'role')
    search_fields = ('user__username', 'event__title')
    actions = ['remove_users_from_event']

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.annotate(total_user_signups=Count('user__signups'))

    @admin.display(description="Wydarzenie", ordering='event__title')
    def event_with_marker(self, obj):
        extra = obj.total_user_signups - 1
        if extra > 0:
            return format_html(
                '{} <span style="background:#f59e0b; color:#000; font-weight:bold; padding:1px 6px; border-radius:4px; margin-left:6px;" title="Ten gracz jest zapisany łącznie na {} wydarzeń">+{}</span>',
                obj.event,
                obj.total_user_signups,
                extra
            )
        return obj.event

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "user":
            # Sprawdzanie, czy uzytkownik jest juz zapisany
            field = super().formfield_for_foreignkey(db_field, request, **kwargs)
            signups_map = {
                s.user_id: s.event.title
                for s in SignUp.objects.select_related('event').all()
            }
            # Lista uzytkownikow ze statusem
            def custom_label(user_obj):
                if user_obj.id in signups_map:
                    return f"🔴 {user_obj.username} [ZAPISANY: {signups_map[user_obj.id]}]"
                return f"🟢 {user_obj.username} [WOLNY]"
            field.label_from_instance = custom_label
            return field
        return super().formfield_for_foreignkey(db_field, request, **kwargs)


    def get_actions(self, request):
        actions = super().get_actions(request)
        if 'delete_selected' in actions:
            del actions['delete_selected']
        return actions

    @admin.action(description="Delete selected user from event")
    def remove_users_from_event(self, request, queryset):
        count = queryset.count()
        queryset.delete()
        self.message_user(request, f"Usunięto {count} zapis(ów) z wydarzeń.")
