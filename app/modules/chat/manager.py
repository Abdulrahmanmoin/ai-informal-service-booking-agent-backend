from fastapi import WebSocket
from typing import Dict, List, Set
from uuid import UUID

class ConnectionManager:
    def __init__(self):
        # active_connections: {user_id: [WebSocket, ...]}
        self.active_connections: Dict[UUID, List[WebSocket]] = {}

    async def connect(self, websocket: WebSocket, user_id: UUID):
        await websocket.accept()
        if user_id not in self.active_connections:
            self.active_connections[user_id] = []
        self.active_connections[user_id].append(websocket)

    def disconnect(self, websocket: WebSocket, user_id: UUID):
        if user_id in self.active_connections:
            self.active_connections[user_id].remove(websocket)
            if not self.active_connections[user_id]:
                del self.active_connections[user_id]

    async def send_personal_message(self, message: dict, user_id: UUID):
        if user_id in self.active_connections:
            for connection in self.active_connections[user_id]:
                await connection.send_json(message)

    async def broadcast_to_session(self, message: dict, participant_ids: List[UUID]):
        for user_id in participant_ids:
            await self.send_personal_message(message, user_id)

manager = ConnectionManager()
