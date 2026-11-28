from django.urls import path
from . import views
app_name='planner'
urlpatterns=[path("history/<int:pk>/",views.history,name="history"),path('',views.index,name='index'),path('availability/',views.availability,name='availability'),path('override/',views.override,name='override'),path('override/<int:pk>/delete/',views.remove_override,name='remove_override'),path('generate/',views.regenerate,name='generate'),path('task/<int:pk>/complete/',views.complete,name='complete')]
