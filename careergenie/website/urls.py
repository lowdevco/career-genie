from django.urls import path

from . import views

urlpatterns = [
    path('', views.index, name='home'),
    path('about/', views.about, name='about'),
    path('features/', views.features, name='features'),

    path('login/', views.login_view, name='login'),
    path('register/', views.register_view, name='register'),
    path('logout/', views.logout_view, name='logout'),

    path('dashboard/', views.dashboard, name='dashboard'),
    path('profile/', views.profile, name='profile'),
    path('career/', views.career, name='career'),
    path('career/select/', views.select_career, name='select_career'),
    path('journey/', views.journey, name='journey'),
    path('journey/step/<int:pk>/toggle/', views.toggle_step, name='toggle_step'),
    path('journey/step/<int:pk>/links/', views.find_links, name='find_links'),
    path('journey/skill/<int:pk>/toggle/', views.toggle_skill, name='toggle_skill'),
    path('ai-assistant/', views.assistant, name='assistant'),
]
