
from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='home'),
    path('login/', views.login_view, name='login'),
    path('register/', views.register_view, name='register'),
    path('logout/', views.logout_view, name='logout'),
    path('Dashboard/', views.dashboard, name='Dashboard'),
    path('Career/', views.career, name='Career'),
    path('Resources/', views.resources, name='Resources'),
    path('Progress/', views.progress, name='Progress'),
    path('Profile/', views.profile, name='Profile'),
    path('Roadmap/', views.roadmap, name='Roadmap'),
    path('Skills/', views.skills, name='Skills'),
    path('AI Assistant/', views.assistant, name='AI Assistant'),
                
            
        

        


]
