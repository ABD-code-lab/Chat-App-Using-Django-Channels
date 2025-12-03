# chat/urls.py
from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('chat/<uuid:room_id>/', views.chat_room, name='chat_room'),
    path('start-chat/<int:user_id>/', views.start_chat, name='start_chat'),
    path('api/messages/<uuid:room_id>/', views.get_messages, name='get_messages'),
    path('api/send-message/<uuid:room_id>/', views.send_message, name='send_message'),
]