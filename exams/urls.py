from django.urls import path
from . import views
app_name='exams'
urlpatterns=[path('',views.index,name='index'),path('add/',views.edit,name='add'),path('<int:pk>/edit/',views.edit,name='edit'),path('<int:pk>/delete/',views.delete,name='delete')]
