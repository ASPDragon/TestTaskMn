from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from django.views.decorators.csrf import ensure_csrf_cookie
from .models import Item
from .nats_client import publish_message
from .serializers import ItemSerializer

@api_view(["GET", "POST"])
@permission_classes([AllowAny])
@ensure_csrf_cookie
def item_list(request):
    if request.method == "GET":
        items = Item.objects.all()
        serializer = ItemSerializer(items, many=True)
        return Response(serializer.data)
    elif request.method == "POST":
        serializer = ItemSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        publish_message("item_added", serializer.data)
        return Response(serializer.data)
    return None
