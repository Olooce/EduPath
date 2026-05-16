from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    UserViewSet, AssessmentViewSet, QuestionViewSet, 
    AnswerViewSet, StoryViewSet, SentenceViewSet, ComicViewSet,
    RegisterView, LoginView, LogoutView, StatsView, WritingSkillsView, ConfigView,
    StudentCompetencyProfileViewSet, CurriculumPlanViewSet, AdminStudentScoresView
)

router = DefaultRouter(trailing_slash=False)
router.register(r'users', UserViewSet)
router.register(r'assessments', AssessmentViewSet)
router.register(r'questions', QuestionViewSet)
router.register(r'answers', AnswerViewSet)
router.register(r'stories', StoryViewSet)
router.register(r'sentences', SentenceViewSet)
router.register(r'comics', ComicViewSet)
router.register(r'competency-profile', StudentCompetencyProfileViewSet, basename='competency-profile')
router.register(r'curriculum-plan', CurriculumPlanViewSet, basename='curriculum-plan')

urlpatterns = [
    path('', include(router.urls)),
    path('auth/register', RegisterView.as_view(), name='register'),
    path('auth/login', LoginView.as_view(), name='login'),
    path('auth/logout', LogoutView.as_view(), name='logout'),
    path('stats', StatsView.as_view(), name='stats'),
    path('writing-skills/analysis/overview', WritingSkillsView.as_view(), name='writing_skills_overview'),
    path('writing-skills/analysis', WritingSkillsView.as_view(), name='writing_skills'),
    path('admin/student-scores', AdminStudentScoresView.as_view(), name='admin_student_scores'),
    path('config', ConfigView.as_view(), name='config'),
]
