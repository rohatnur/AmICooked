from django.urls import path
from .views import index,historical
app_name='simulation'
urlpatterns=[path('',index,name='index'),path('history/<int:pk>/',historical,name='historical')]
