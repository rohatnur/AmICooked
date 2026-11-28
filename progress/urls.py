from django.urls import path
from .views import index,edit
app_name='progress'
urlpatterns=[path('<int:pk>/edit/',edit,name='edit'),path('',index,name='index')]
