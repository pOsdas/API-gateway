from django.urls import path, include

urlpatterns = [
    path("companies/", include("app.api.v1.companies.urls")),
    path("users/", include("app.api.v1.users.urls")),
    path("other/", include("app.api.v1.other.urls"))
]