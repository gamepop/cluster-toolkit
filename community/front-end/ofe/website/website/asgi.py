import os

from channels.auth import AuthMiddlewareStack
from channels.routing import ProtocolTypeRouter, URLRouter
from django.core.asgi import get_asgi_application
import ghpcfe.routing

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "website.settings")

application = ProtocolTypeRouter(
    {
        "http": get_asgi_application(),
        "websocket": AuthMiddlewareStack(
            URLRouter(ghpcfe.routing.websocket_urlpatterns)
        ),
    }
)
