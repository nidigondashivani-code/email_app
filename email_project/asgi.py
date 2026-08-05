import os
from django.core.asgi import get_asgi_application
from channels.routing import ProtocolTypeRouter, URLRouter
from channels.auth import AuthMiddlewareStack
from django.urls import path
from email_app.consumers import EmailNotificationConsumer

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'email_project.settings')

django_asgi_app = get_asgi_application()

application = ProtocolTypeRouter({
    "http": django_asgi_app,
    "websocket": AuthMiddlewareStack(
        URLRouter([
            path("ws/notifications/", EmailNotificationConsumer.as_asgi()),
        ])
    ),
})
