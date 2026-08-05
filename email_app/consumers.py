import json
from channels.generic.websocket import AsyncWebsocketConsumer

class EmailNotificationConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.group_name = 'email_notifications'
        if self.channel_layer:
            await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()

    async def disconnect(self, close_code):
        if self.channel_layer:
            await self.channel_layer.group_discard(self.group_name, self.channel_name)

    async def receive(self, text_data):
        try:
            data = json.loads(text_data)
            if self.channel_layer:
                await self.channel_layer.group_send(
                    self.group_name,
                    {
                        'type': 'send_notification',
                        'payload': data
                    }
                )
            else:
                await self.send(text_data=json.dumps(data))
        except Exception as e:
            print("WebSockets receive exception:", e)

    async def send_notification(self, event):
        payload = event.get('payload', {})
        await self.send(text_data=json.dumps(payload))
