from django.urls import path
from django.contrib.auth import views as auth_views
from . import web_views

urlpatterns = [
    # Widoki publiczne
    path('', web_views.event_list_web, name='event-list-web'),
    path('events/<int:pk>/', web_views.event_detail_web, name='event-detail-web'),
    path('ships/', web_views.ship_list_web, name='ship-list-web'),
    

    # Autoryzacja i Panel Gracza
    path('register/', web_views.register_web, name='register'),
    path('login/', auth_views.LoginView.as_view(template_name='fleet_app/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('my-hangar/', web_views.my_hangar_web, name='my-hangar'),
    path('events/<int:pk>/join/', web_views.join_event_web, name='join-event-web'),
    path('events/<int:pk>/leave/', web_views.leave_event_web, name='leave-event-web'),
    path('signups/<int:signup_id>/change-role/', web_views.change_own_role_web, name='change-own-role'),
    path('events/<int:pk>/deploy-ship/', web_views.deploy_own_ship_web, name='deploy-own-ship'),


    # Osobne widoki Admina
    path('staff/events/create/', web_views.admin_create_event_web, name='admin-create-event'),
    path('staff/transfer-events/', web_views.admin_transfer_events_web, name='admin-transfer-events'),
    path('staff/events/<int:pk>/fleet-board/', web_views.admin_fleet_board_web, name='admin-fleet-board'),
]