# Социальные сети
from rest_framework import status
from rest_framework.response import Response
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from drf_spectacular.utils import extend_schema

from app.models import SocialNetworks
from app.api.v1.other.serializers import NetworkSerializer


@extend_schema(
    tags=["Other"],
    responses=NetworkSerializer
)
@permission_classes([IsAuthenticated])
@api_view(["GET"])
def get_social_networks(request):
    """Получить соцсети альты"""
    links = SocialNetworks.get_solo()
    serializer = NetworkSerializer(links)
    return Response(serializer.data, status=status.HTTP_200_OK)
