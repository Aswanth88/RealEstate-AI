import json
from typing import Dict
from fastapi import WebSocket
from loguru import logger


class ConnectionManager:
    def __init__(self):
        self.active: Dict[str, WebSocket] = {}

    async def connect(self, ws: WebSocket, lead_id: str):
        # Close any existing connection for this lead
        if lead_id in self.active:
            old_ws = self.active[lead_id]
            try:
                await old_ws.close()
                logger.info(f"Closed old connection for lead {lead_id}")
            except Exception as e:
                logger.warning(f"Error closing old connection for {lead_id}: {e}")
        await ws.accept()
        self.active[lead_id] = ws
        logger.info(f"Lead {lead_id} connected via WebSocket")

    def disconnect(self, lead_id: str):
        self.active.pop(lead_id, None)
        logger.info(f"Lead {lead_id} disconnected")

    async def send(self, lead_id: str, data: dict):
        ws = self.active.get(lead_id)
        if ws:
            try:
                await ws.send_text(json.dumps(data))
            except Exception as e:
                logger.warning(f"Send failed for {lead_id}: {e}")
                self.disconnect(lead_id)

    async def broadcast(self, data: dict, exclude: str = None):
        for lid, ws in list(self.active.items()):
            if lid != exclude:
                try:
                    await ws.send_text(json.dumps(data))
                except Exception:
                    self.disconnect(lid)