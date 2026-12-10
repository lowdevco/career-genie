
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth.models import User
from .models import StudentProfile

#  Auth Views

def login_view(request):
    if request.method == 'POST':
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '')

        user = User.objects.filter(email=email).first()
        if user is not None:
            authenticated_user = authenticate(
                request,
                username=user.username,
                password=password
            )

            if authenticated_user is not None:
                login(request, authenticated_user)
                return redirect('Dashboard')

            messages.error(request, 'Incorrect password.')
        else:
            messages.error(request, 'Account not found.')

    return render(request, 'login.html')


def register_view(request):
    if request.method == 'POST':
        full_name = request.POST.get('full_name', '').strip()
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '')
        education = request.POST.get('education', '').strip()

        if not email or not password:
            messages.error(request, 'Email and password are required.')
        elif User.objects.filter(email=email).exists() or User.objects.filter(username=email).exists():
            messages.error(request, 'An account with this email already exists.')
        else:
            user = User.objects.create_user(
                username=email,
                email=email,
                password=password,
            )
            StudentProfile.objects.create(
                user=user,
                full_name=full_name or email,
                education=education,
            )
            login(request, user)
            return redirect('Dashboard')

    return render(request, 'Register.html')


def logout_view(request):
    logout(request)
    return redirect('login')



# Website Views 


def index(request):
    return render(request, 'index.html')


def about(request):
    return render(request, 'about.html')


def features(request):
    return render(request, 'features.html')




# Dashboard Views


@login_required(login_url='login')
def dashboard(request):
    return render(request, 'dashboard.html')


@login_required(login_url='login')
def career(request):
    return render(request, 'career.html')


@login_required(login_url='login')
def resources(request):
    return render(request, 'resources.html')


@login_required(login_url='login')
def progress(request):
    return render(request, 'progress.html')


@login_required(login_url='login')
def profile(request):
    return render(request, 'profile.html')


@login_required(login_url='login')
def roadmap(request):
    return render(request, 'roadmap.html')


@login_required(login_url='login')
def skills(request):
    return render(request, 'skills.html')


@login_required(login_url='login')
def assistant(request):
    return render(request, 'assistant.html')




 






