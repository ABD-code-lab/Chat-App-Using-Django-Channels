# chat/models.py
from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
import uuid

class ChatRoom(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255, blank=True, null=True)
    participants = models.ManyToManyField(User, related_name='chat_rooms')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        if self.name:
            return self.name
        return f"Chat {self.id}"
    
    def get_other_user(self, current_user):
        """Get the other user in the chat room"""
        return self.participants.exclude(id=current_user.id).first()
    
    @classmethod
    def get_or_create_room(cls, user1, user2):
        """Get or create a chat room between two users"""
        # Check if a room already exists between these two users
        rooms = cls.objects.filter(participants=user1).filter(participants=user2)
        
        if rooms.exists():
            return rooms.first()
        
        # Create new room
        room = cls.objects.create()
        room.participants.add(user1, user2)
        return room

class Message(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    room = models.ForeignKey(ChatRoom, on_delete=models.CASCADE, related_name='messages')
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_messages')
    content = models.TextField()
    timestamp = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False)
    
    class Meta:
        ordering = ['timestamp']
    
    def __str__(self):
        return f"{self.sender.username}: {self.content[:50]}"
    
    def mark_as_read(self):
        self.is_read = True
        self.save()