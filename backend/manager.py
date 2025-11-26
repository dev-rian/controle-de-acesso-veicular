from fastapi import WebSocket
from typing import List

class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def broadcast_log(self, log_data: dict):
        # Envia o novo log para todos os navegadores conectados
        for connection in self.active_connections:
            try:
                await connection.send_json(log_data)
            except:
                pass

manager = ConnectionManager()