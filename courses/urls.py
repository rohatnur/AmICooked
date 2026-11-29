from django.urls import path
from . import views

app_name = 'courses'

urlpatterns = [
    path('', views.course_list, name='course_list'),
    path('add/', views.course_create, name='course_create'),
    path('<int:pk>/', views.course_detail, name='course_detail'),
    path('<int:pk>/edit/', views.course_update, name='course_update'),
    path('<int:pk>/delete/', views.course_delete, name='course_delete'),

    path('<int:course_pk>/lectures/bulk/', views.lecture_bulk, name='lecture_bulk'),
    path('<int:course_pk>/lectures/add/', views.lecture_create, name='lecture_create'),
    path('lectures/<int:pk>/progress/', views.lecture_progress, name='lecture_progress'),
    path('lectures/<int:pk>/edit/', views.lecture_update, name='lecture_update'),
    path('lectures/<int:pk>/delete/', views.lecture_delete, name='lecture_delete'),
]