import csv
from django.contrib import admin
from django.http import HttpResponse
from .models import (
    User, Assessment, Question, Answer, Story, Sentence, Comic,
    Strand, SubStrand, StudentCompetencyProfile, CurriculumPlan, CurriculumResource
)

@admin.action(description='Export selected to CSV')
def export_as_csv(modeladmin, request, queryset):
    meta = modeladmin.model._meta
    field_names = [field.name for field in meta.fields]

    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename={meta}.csv'
    writer = csv.writer(response)

    writer.writerow(field_names)
    for obj in queryset:
        row = writer.writerow([getattr(obj, field) for field in field_names])

    return response

@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ('username', 'email', 'role', 'initial_assessment_completed', 'is_staff', 'created_at')
    list_filter = ('role', 'is_staff', 'initial_assessment_completed')
    search_fields = ('username', 'email')
    actions = [export_as_csv]

@admin.register(Assessment)
class AssessmentAdmin(admin.ModelAdmin):
    list_display = ('title', 'user', 'score', 'status', 'created_at')
    list_filter = ('status', 'category')
    search_fields = ('title', 'user__username')
    actions = [export_as_csv]

@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ('category', 'question_type', 'strand', 'correct_answer')
    list_filter = ('question_type', 'category', 'strand')
    search_fields = ('masked_sentence', 'error_sentence')

@admin.register(Answer)
class AnswerAdmin(admin.ModelAdmin):
    list_display = ('assessment', 'user', 'is_correct', 'created_at')
    list_filter = ('is_correct',)
    search_fields = ('answer_text', 'user__username')

@admin.register(Story)
class StoryAdmin(admin.ModelAdmin):
    list_display = ('title', 'user', 'performance_score', 'status', 'created_at')
    list_filter = ('status',)
    search_fields = ('title', 'user__username')
    actions = [export_as_csv]

@admin.register(Sentence)
class SentenceAdmin(admin.ModelAdmin):
    list_display = ('story', 'original_text', 'corrected_text', 'created_at')
    search_fields = ('original_text', 'corrected_text')

@admin.register(Comic)
class ComicAdmin(admin.ModelAdmin):
    list_display = ('title', 'user', 'story', 'done_on')
    search_fields = ('title', 'user__username')

@admin.register(Strand)
class StrandAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'subject', 'display_order', 'is_active')
    list_filter = ('subject', 'is_active')
    search_fields = ('name', 'code')

@admin.register(SubStrand)
class SubStrandAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'parent_strand', 'display_order')
    list_filter = ('parent_strand',)
    search_fields = ('name', 'code')

@admin.register(StudentCompetencyProfile)
class StudentCompetencyProfileAdmin(admin.ModelAdmin):
    list_display = ('student', 'strand', 'score', 'confidence_count', 'updated_at')
    list_filter = ('strand',)
    search_fields = ('student__username', 'strand__name')

class CurriculumResourceInline(admin.TabularInline):
    model = CurriculumResource
    extra = 1

@admin.register(CurriculumPlan)
class CurriculumPlanAdmin(admin.ModelAdmin):
    list_display = ('student', 'baseline_avg_score', 'post_completion_score', 'is_active', 'created_at')
    list_filter = ('is_active',)
    search_fields = ('student__username',)
    inlines = [CurriculumResourceInline]

@admin.register(CurriculumResource)
class CurriculumResourceAdmin(admin.ModelAdmin):
    list_display = ('title', 'plan', 'sub_strand', 'content_type', 'is_completed')
    list_filter = ('content_type', 'is_completed')
    search_fields = ('title', 'plan__student__username')
