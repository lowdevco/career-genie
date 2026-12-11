import hashlib

from django.contrib.auth.models import User
from django.db import models


class StudentProfile(models.Model):
    YEAR_CHOICES = [
        ('High School', 'High School'),
        ('First Year', 'First Year'),
        ('Second Year', 'Second Year'),
        ('Third Year', 'Third Year'),
        ('Final Year', 'Final Year'),
        ('Graduate', 'Graduate'),
        ('Working Professional', 'Working Professional'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    full_name = models.CharField(max_length=100)
    phone = models.CharField(max_length=20, blank=True)
    location = models.CharField(max_length=100, blank=True)
    college = models.CharField(max_length=150, blank=True)
    education = models.CharField('Course / qualification', max_length=150, blank=True)
    year = models.CharField('Academic year', max_length=30, blank=True, choices=YEAR_CHOICES)
    interests = models.TextField(max_length=1000, blank=True)
    skills = models.TextField(max_length=1000, blank=True)
    dislikes = models.TextField('Dislikes or tasks to avoid', max_length=1000, blank=True)
    career_goal = models.CharField(max_length=150, blank=True)
    accessibility_needs = models.CharField('Accessibility or work preferences', max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    COMPLETION_FIELDS = [
        'full_name', 'phone', 'location', 'college', 'education',
        'year', 'interests', 'skills', 'career_goal',
    ]

    def __str__(self):
        return self.full_name

    @property
    def completion(self):
        filled = sum(1 for name in self.COMPLETION_FIELDS if getattr(self, name))
        return round(filled * 100 / len(self.COMPLETION_FIELDS))

    @property
    def avatar_url(self):
        # Seed is a hash of the account id, so the avatar is stable and no personal data leaves the site.
        seed = hashlib.sha256(f'careergenie-avatar-{self.user_id}'.encode()).hexdigest()[:16]
        return f'https://api.dicebear.com/9.x/notionists/svg?seed={seed}&backgroundColor=f1e6ff,e4d0ff,d4b8f8'

    def as_prompt(self):
        rows = [
            ('Education', f'{self.education} {self.year}'.strip()),
            ('Interests', self.interests),
            ('Current skills', self.skills),
            ('Dislikes or tasks to avoid', self.dislikes),
            ('Career goal', self.career_goal),
            ('Accessibility or work preferences', self.accessibility_needs),
            ('Location', self.location),
        ]
        return '\n'.join(f'{label}: {value or "not provided"}' for label, value in rows)


class CareerSuggestion(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='career_suggestions')
    title = models.CharField(max_length=120)
    summary = models.TextField(blank=True)
    reason = models.TextField(blank=True)
    key_skills = models.CharField(max_length=400, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['id']

    def __str__(self):
        return self.title

    @property
    def key_skills_list(self):
        return [skill.strip() for skill in self.key_skills.split(',') if skill.strip()]


class CareerPath(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='career_paths')
    title = models.CharField(max_length=120)
    summary = models.TextField(blank=True)
    strengths = models.JSONField(default=list, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-is_active', '-created_at']

    def __str__(self):
        return self.title

    @property
    def progress(self):
        steps = list(self.steps.all())
        if not steps:
            return 0
        return round(sum(step.completed for step in steps) * 100 / len(steps))


class SkillGap(models.Model):
    path = models.ForeignKey(CareerPath, on_delete=models.CASCADE, related_name='skill_gaps')
    name = models.CharField(max_length=100)
    reason = models.TextField(blank=True)
    how_to_learn = models.TextField(blank=True)
    acquired = models.BooleanField(default=False)

    class Meta:
        ordering = ['id']

    def __str__(self):
        return self.name


class RoadmapStep(models.Model):
    path = models.ForeignKey(CareerPath, on_delete=models.CASCADE, related_name='steps')
    order = models.PositiveSmallIntegerField()
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    duration = models.CharField(max_length=60, blank=True)
    resources = models.TextField(blank=True)
    links = models.JSONField(default=list, blank=True)
    links_checked = models.BooleanField(default=False)
    completed = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['order']

    def __str__(self):
        return self.title


class ChatMessage(models.Model):
    ROLE_CHOICES = [('user', 'Student'), ('assistant', 'CareerGenie')]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='chat_messages')
    role = models.CharField(max_length=10, choices=ROLE_CHOICES)
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at', 'id']
