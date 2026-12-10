from django.urls import path
from . import views

urlpatterns = [

    # Website Pages
    path('', views.index, name='home'),
    path('about/', views.about, name='about'),
    path('features/', views.features, name='features'),

    # Authentication
    path('login/', views.login_view, name='login'),
    path('register/', views.register_view, name='register'),
    path('logout/', views.logout_view, name='logout'),

    # Dashboard Pages
    path('Dashboard/', views.dashboard, name='Dashboard'),
    path('Career/', views.career, name='Career'),
    path('Resources/', views.resources, name='Resources'),
    path('Progress/', views.progress, name='Progress'),
    path('Profile/', views.profile, name='Profile'),
    path('Roadmap/', views.roadmap, name='Roadmap'),
    path('Skills/', views.skills, name='Skills'),
    path('AI-Assistant/', views.assistant, name='AI Assistant'),

]