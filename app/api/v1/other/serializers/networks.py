from rest_framework import serializers
from app.models import SocialNetworks


class NetworkSerializer(serializers.ModelSerializer):
    class Meta:
        model = SocialNetworks
        fields = ['telegram', 'youtube', 'vk']
