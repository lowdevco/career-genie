from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from . import ai
from .forms import CareerSearchForm, ProfileForm
from .models import CareerPath, CareerSuggestion, ChatMessage, RoadmapStep, SkillGap, StudentProfile

CHAT_HISTORY_LIMIT = 12


def get_profile(user):
    profile, _ = StudentProfile.objects.get_or_create(
        user=user, defaults={'full_name': user.get_full_name() or user.username}
    )
    return profile


def active_path(user):
    return user.career_paths.filter(is_active=True).prefetch_related('steps', 'skill_gaps').first()


def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    if request.method == 'POST':
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '')
        user = User.objects.filter(email__iexact=email).first()
        authenticated_user = user and authenticate(request, username=user.username, password=password)
        if authenticated_user:
            login(request, authenticated_user)
            return redirect('dashboard')
        messages.error(request, 'Incorrect email or password.')
    return render(request, 'login.html')


def register_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    if request.method == 'POST':
        full_name = request.POST.get('full_name', '').strip()[:100]
        email = request.POST.get('email', '').strip().lower()
        password = request.POST.get('password', '')

        if not email or not password:
            messages.error(request, 'Email and password are required.')
        elif len(password) < 8:
            messages.error(request, 'Password must be at least 8 characters.')
        elif User.objects.filter(email__iexact=email).exists() or User.objects.filter(username__iexact=email).exists():
            messages.error(request, 'An account with this email already exists.')
        else:
            user = User.objects.create_user(username=email, email=email, password=password)
            StudentProfile.objects.create(user=user, full_name=full_name or email)
            login(request, user)
            messages.success(request, 'Account created. Complete your profile so recommendations fit you.')
            return redirect('profile')
    return render(request, 'Register.html')


@require_POST
def logout_view(request):
    logout(request)
    return redirect('login')


def index(request):
    return render(request, 'index.html')


def about(request):
    return render(request, 'about.html')


def features(request):
    return render(request, 'features.html')


@login_required
def dashboard(request):
    return render(request, 'dashboard.html', {
        'profile': get_profile(request.user),
        'path': active_path(request.user),
        'suggestion_count': request.user.career_suggestions.count(),
        'chat_count': request.user.chat_messages.filter(role='user').count(),
    })


@login_required
def profile(request):
    student = get_profile(request.user)
    form = ProfileForm(request.POST or None, instance=student)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Profile saved.')
        return redirect('profile')
    return render(request, 'profile.html', {'form': form, 'profile': student})


@login_required
def career(request):
    student = get_profile(request.user)
    form = CareerSearchForm(request.POST or None, instance=student)
    if request.method == 'POST' and form.is_valid():
        student = form.save()
        try:
            careers = ai.suggest_careers(student)
        except ai.AIUnavailable as exc:
            messages.error(request, f'Could not get career suggestions right now. {exc}')
        else:
            with transaction.atomic():
                request.user.career_suggestions.all().delete()
                CareerSuggestion.objects.bulk_create(
                    CareerSuggestion(user=request.user, **item) for item in careers
                )
            messages.success(request, 'Here are careers matched to your profile. Choose one to build your journey.')
            return redirect('/career/#results')
    path = active_path(request.user)
    suggestions = list(request.user.career_suggestions.all())
    for suggestion in suggestions:
        suggestion.is_current = bool(path) and suggestion.title.lower() == path.title.lower()
    return render(request, 'career.html', {'form': form, 'suggestions': suggestions, 'path': path})


@login_required
@require_POST
def select_career(request):
    title = request.POST.get('title', '').strip()[:120]
    if not title:
        messages.error(request, 'Enter or choose a career first.')
        return redirect('career')

    existing = request.user.career_paths.filter(title__iexact=title).first()
    student = get_profile(request.user)
    if existing:
        path = existing
    else:
        try:
            plan = ai.build_career_plan(student, title)
        except ai.AIUnavailable as exc:
            messages.error(request, f'Could not build a plan for {title} right now. {exc}')
            return redirect('career')
        suggestion = request.user.career_suggestions.filter(title__iexact=title).first()
        with transaction.atomic():
            path = CareerPath.objects.create(
                user=request.user,
                title=title,
                summary=plan['summary'] or (suggestion.summary if suggestion else ''),
                strengths=plan['strengths'],
            )
            SkillGap.objects.bulk_create(SkillGap(path=path, **gap) for gap in plan['skill_gaps'])
            RoadmapStep.objects.bulk_create(
                RoadmapStep(path=path, order=number, **step)
                for number, step in enumerate(plan['roadmap'], start=1)
            )

    request.user.career_paths.exclude(pk=path.pk).update(is_active=False)
    if not path.is_active:
        path.is_active = True
        path.save(update_fields=['is_active'])
    student.career_goal = path.title
    student.save(update_fields=['career_goal', 'updated_at'])
    messages.success(request, f'{path.title} is now your active career.')
    return redirect('journey')


@login_required
def journey(request):
    path = active_path(request.user)
    return render(request, 'journey.html', {
        'path': path,
        'completed_steps': sum(s.completed for s in path.steps.all()) if path else 0,
        'acquired_skills': sum(g.acquired for g in path.skill_gaps.all()) if path else 0,
        'other_paths': request.user.career_paths.filter(is_active=False).prefetch_related('steps'),
    })


@login_required
@require_POST
def toggle_step(request, pk):
    step = get_object_or_404(RoadmapStep, pk=pk, path__user=request.user)
    step.completed = not step.completed
    step.completed_at = timezone.now() if step.completed else None
    step.save(update_fields=['completed', 'completed_at'])
    return redirect(f'/journey/#step-{step.pk}')


@login_required
@require_POST
def find_links(request, pk):
    step = get_object_or_404(RoadmapStep.objects.select_related('path'), pk=pk, path__user=request.user)
    try:
        step.links = ai.find_step_links(step.path.title, step)
    except ai.AIUnavailable as exc:
        messages.error(request, f'Could not search for links right now. {exc}')
    else:
        step.links_checked = True
        step.save(update_fields=['links', 'links_checked'])
    return redirect(f'/journey/#step-{step.pk}')


@login_required
@require_POST
def toggle_skill(request, pk):
    gap = get_object_or_404(SkillGap, pk=pk, path__user=request.user)
    gap.acquired = not gap.acquired
    gap.save(update_fields=['acquired'])
    return redirect(f'/journey/#skill-{gap.pk}')


@login_required
def assistant(request):
    draft = ''
    if request.method == 'POST':
        if 'clear' in request.POST:
            request.user.chat_messages.all().delete()
            return redirect('assistant')

        draft = request.POST.get('message', '').strip()[:2000]
        if draft:
            recent = list(request.user.chat_messages.order_by('-created_at', '-id')[:CHAT_HISTORY_LIMIT - 1])
            history = [{'role': m.role, 'content': m.content} for m in reversed(recent)]
            history.append({'role': 'user', 'content': draft})
            try:
                reply = ai.assistant_reply(get_profile(request.user), active_path(request.user), history)
            except ai.AIUnavailable as exc:
                messages.error(request, f'The assistant is unavailable right now. {exc}')
            else:
                ChatMessage.objects.bulk_create([
                    ChatMessage(user=request.user, role='user', content=draft),
                    ChatMessage(user=request.user, role='assistant', content=reply),
                ])
                return redirect('/ai-assistant/#latest')

    return render(request, 'assistant.html', {
        'chat': request.user.chat_messages.all(),
        'draft': draft,
        'path': active_path(request.user),
    })
