from django.urls import path
from . import views

urlpatterns = [
    # Wydarzenia (Events)
    path('events/', views.event_list_api, name='event-list'),
    path('events/<int:pk>/', views.event_detail_api, name='event-detail'),

    # Zapisy i wypisywanie się z wydarzeń (Sign Up / Sign Out)
    path('events/<int:event_id>/signup/', views.event_signup_api, name='event-signup'),
    path('events/<int:event_id>/signout/', views.event_signout_api, name='event-signout'),

    # Ogólna lista statków z gry (Ships)
    path('ships/', views.ship_list_api, name='ship-list'),

    # Statki konkretnego gracza (Player Ships)
    path('player-ships/', views.player_ship_list_api, name='player-ship-list'),
]
