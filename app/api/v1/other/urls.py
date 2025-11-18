from django.urls import path

from .social_networks import get_social_networks

urlpatterns = [
    # Соцсети
    path('social-networks/', get_social_networks, name='get_social_networks'),

]
