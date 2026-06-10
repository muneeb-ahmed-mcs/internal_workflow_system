# workflow/urls.py
from django.urls import path
from . import views

urlpatterns = [
    path('', views.request_list, name='request_list'),
    path('request/<int:pk>/submit/', views.submit_request, name='submit_request'),
    path('request/<int:pk>/approve/', views.process_approval, name='process_approval'),
]