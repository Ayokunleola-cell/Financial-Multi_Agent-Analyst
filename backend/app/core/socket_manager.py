
import socketio
from typing import Any, Dict, List, Optional

class SocketManager:
    """
    Manages WebSocket connections and real-time event broadcasting.
    """
    def __init__(self):
        self.sio = socketio.AsyncServer(
            async_mode='asgi',
            cors_allowed_origins='*',
            logger=True,
            engineio_logger=True
        )
        self.app = socketio.ASGIApp(self.sio, socketio_path='')
        self.connected_clients: Dict[str, str] = {}  # sid -> user_id

        # Register event handlers
        self.sio.on('connect', self.connect)
        self.sio.on('disconnect', self.disconnect)
        self.sio.on('authenticate', self.authenticate)

    async def connect(self, sid, environ):
        print(f"Client connected: {sid}")
        await self.sio.emit('connection_success', {'message': 'Connected to Real-Time Server'}, room=sid)

    async def disconnect(self, sid):
        if sid in self.connected_clients:
            print(f"Client disconnected: {sid} (User: {self.connected_clients[sid]})")
            del self.connected_clients[sid]
        else:
            print(f"Client disconnected: {sid}")

    async def authenticate(self, sid, data):
        """
        Authenticate a socket connection. 
        In a real app, validate the token here.
        """
        token = data.get('token')
        user_id = data.get('user_id', 'anonymous')
        
        # Simple mock authentication for now
        if token:
            self.connected_clients[sid] = user_id
            await self.sio.emit('auth_success', {'user_id': user_id}, room=sid)
            print(f"Client authenticated: {sid} -> {user_id}")
        else:
            await self.sio.emit('auth_error', {'message': 'No token provided'}, room=sid)
            await self.sio.disconnect(sid)

    async def broadcast_notification(self, title: str, message: str, type: str = 'info'):
        """
        Broadcast a notification to all connected clients.
        """
        payload = {
            'title': title,
            'message': message,
            'type': type,
            'timestamp': str(datetime.now())
        }
        await self.sio.emit('notification', payload)

    async def send_to_user(self, user_id: str, event: str, data: Any):
        """
        Send an event to a specific user.
        """
        # Find all SIDs for this user (could be multiple tabs/devices)
        target_sids = [sid for sid, uid in self.connected_clients.items() if uid == user_id]
        
        for sid in target_sids:
            await self.sio.emit(event, data, room=sid)

# Singleton instance
socket_manager = SocketManager()
from datetime import datetime
