from django.contrib import admin

from .models import CareerPath, CareerSuggestion, ChatMessage, RoadmapStep, SkillGap, StudentProfile


@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    list_display = ['full_name', 'user', 'education', 'career_goal', 'updated_at']
    search_fields = ['full_name', 'user__email']


class SkillGapInline(admin.TabularInline):
    model = SkillGap
    extra = 0


class RoadmapStepInline(admin.TabularInline):
    model = RoadmapStep
    extra = 0


@admin.register(CareerPath)
class CareerPathAdmin(admin.ModelAdmin):
    list_display = ['title', 'user', 'is_active', 'created_at']
    inlines = [SkillGapInline, RoadmapStepInline]


admin.site.register(CareerSuggestion)
admin.site.register(ChatMessage)
