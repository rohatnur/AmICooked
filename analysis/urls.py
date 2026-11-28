from django.urls import path
from . import views
app_name='analysis'
urlpatterns=[path('',views.index,name='index'),path('<int:pk>/',views.detail,name='detail'),path('<int:pk>/save/',views.save,name='save')]
