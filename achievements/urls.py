from django.urls import path
from .views import index
app_name='achievements'
urlpatterns=[path('',index,name='index')]
