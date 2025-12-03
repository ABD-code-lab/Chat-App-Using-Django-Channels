# chat/views.py
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth.models import User
from django.http import JsonResponse, HttpResponseForbidden
from django.db.models import Q, Subquery, OuterRef
from django.utils import timezone
from .models import ChatRoom, Message
from .forms import CustomUserCreationForm
import json

def register_view(request):
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('home')
    else:
        form = CustomUserCreationForm()
    return render(request, 'chat/register.html', {'form': form})

def login_view(request):
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            user = authenticate(username=username, password=password)
            if user is not None:
                login(request, user)
                return redirect('home')
    else:
        form = AuthenticationForm()
    return render(request, 'chat/login.html', {'form': form})

def logout_view(request):
    logout(request)
    return redirect('login')

@login_required
def home(request):
    # Get all users except current user
    users = User.objects.exclude(id=request.user.id)
    
    # Get chat rooms for current user
    chat_rooms = ChatRoom.objects.filter(participants=request.user)
    
    # Get last message for each room
    last_messages = Message.objects.filter(
        room=OuterRef('pk')
    ).order_by('-timestamp')
    
    rooms_with_last_message = chat_rooms.annotate(
        last_message_content=Subquery(last_messages.values('content')[:1]),
        last_message_time=Subquery(last_messages.values('timestamp')[:1]),
        last_message_sender=Subquery(last_messages.values('sender__username')[:1])
    ).order_by('-last_message_time')
    
    context = {
        'users': users,
        'chat_rooms': rooms_with_last_message,
    }
    return render(request, 'chat/home.html', context)

@login_required
def chat_room(request, room_id):
    room = get_object_or_404(ChatRoom, id=room_id)
    
    # Check if user is a participant in the room
    if request.user not in room.participants.all():
        return HttpResponseForbidden("You are not allowed to access this chat room.")
    
    # Get the other user
    other_user = room.get_other_user(request.user)
    
    # Get messages
    messages = room.messages.all().order_by('timestamp')
    
    # Mark unread messages as read
    unread_messages = room.messages.filter(sender=other_user, is_read=False)
    for message in unread_messages:
        message.mark_as_read()
    
    context = {
        'room': room,
        'other_user': other_user,
        'messages': messages,
    }
    return render(request, 'chat/chat_room.html', context)

@login_required
def start_chat(request, user_id):
    other_user = get_object_or_404(User, id=user_id)
    
    # Get or create chat room
    room = ChatRoom.get_or_create_room(request.user, other_user)
    
    return redirect('chat_room', room_id=room.id)

@login_required
def get_messages(request, room_id):
    room = get_object_or_404(ChatRoom, id=room_id)
    
    if request.user not in room.participants.all():
        return JsonResponse({'error': 'Access denied'}, status=403)
    
    messages = room.messages.all().order_by('timestamp')
    messages_data = []
    
    for message in messages:
        messages_data.append({
            'id': str(message.id),
            'sender_id': message.sender.id,
            'sender_username': message.sender.username,
            'content': message.content,
            'timestamp': message.timestamp.isoformat(),
            'is_read': message.is_read,
        })
    
    return JsonResponse({'messages': messages_data})

@login_required
def send_message(request, room_id):
    if request.method == 'POST':
        room = get_object_or_404(ChatRoom, id=room_id)
        
        if request.user not in room.participants.all():
            return JsonResponse({'error': 'Access denied'}, status=403)
        
        data = json.loads(request.body)
        content = data.get('content', '').strip()
        
        if content:
            message = Message.objects.create(
                room=room,
                sender=request.user,
                content=content
            )
            
            return JsonResponse({
                'success': True,
                'message_id': str(message.id),
                'timestamp': message.timestamp.isoformat(),
            })
    
    return JsonResponse({'error': 'Invalid request'}, status=400)