from django.views.generic import TemplateView
import time
from rest_framework import viewsets, permissions, status, generics
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAdminUser
from .models import (
    User, Assessment, Question, Answer, Story, Sentence, Comic,
    Strand, SubStrand, StudentCompetencyProfile, CurriculumPlan, CurriculumResource
)
from .serializers import (
    UserSerializer, AssessmentSerializer, QuestionSerializer, 
    AnswerSerializer, StorySerializer, SentenceSerializer, ComicSerializer,
    StrandSerializer, SubStrandSerializer, StudentCompetencyProfileSerializer,
    CurriculumPlanSerializer, CurriculumResourceSerializer
)
from .services import StoryService
from django.db import models
from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework.authentication import SessionAuthentication, BasicAuthentication
from rest_framework_simplejwt.authentication import JWTAuthentication


class FrontendView(TemplateView):
    template_name = "index.html"

class WritingSkillsView(generics.RetrieveAPIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, *args, **kwargs):
        user = request.user
        stories = Story.objects.filter(user=user, status='completed')
        avg_score = Story.objects.filter(user=user, status='completed').aggregate(score=models.Avg('performance_score'))['score'] or 0
        
        return Response({
            "overview": {
                "average_score": avg_score,
                "stories_completed": stories.count(),
            },
            "stories": StorySerializer(stories, many=True).data
        })

class LoginSerializer(TokenObtainPairSerializer):
    def validate(self, attrs):
        data = super().validate(attrs)
        data['user'] = UserSerializer(self.user).data
        return data

class LoginView(TokenObtainPairView):
    serializer_class = LoginSerializer
    permission_classes = (AllowAny,)
    authentication_classes = []

class RegisterView(generics.CreateAPIView):
    queryset = User.objects.all()
    permission_classes = (AllowAny,)
    authentication_classes = []
    serializer_class = UserSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        email = serializer.validated_data['email']
        username = serializer.validated_data.get('username') or email.split('@')[0]
        
        user = User.objects.create_user(
            username=username,
            email=email,
            password=serializer.validated_data['password'],
            first_name=serializer.validated_data.get('first_name', ''),
            last_name=serializer.validated_data.get('last_name', ''),
        )
        return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)

class UserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        if self.request.user.is_staff:
            return User.objects.all()
        return User.objects.filter(id=self.request.user.id)

class AssessmentViewSet(viewsets.ModelViewSet):
    queryset = Assessment.objects.all()
    serializer_class = AssessmentSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        if self.request.user.is_staff:
            return Assessment.objects.all()
        return Assessment.objects.filter(user=self.request.user)

    @action(detail=False, methods=['post'])
    def start(self, request):
        session_id = f"sess_{request.user.id}_{int(time.time())}"
        assessment = Assessment.objects.create(
            user=request.user,
            session_id=session_id,
            title=f"Initial Assessment",
            category="General"
        )
        questions = Question.objects.all()
        assessment.questions.set(questions)
        return Response(AssessmentSerializer(assessment).data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=['post'])
    def submit(self, request):
        session_id = request.data.get('session_id')
        question_id = request.data.get('question_id')
        answer_text = request.data.get('answer')
        
        assessment = Assessment.objects.get(session_id=session_id)
        question = Question.objects.get(id=question_id)
        
        is_correct = answer_text.strip().lower() == question.correct_answer.strip().lower()
        
        answer, created = Answer.objects.update_or_create(
            assessment=assessment,
            question=question,
            user=request.user,
            defaults={
                'answer_text': answer_text,
                'is_correct': is_correct,
                'feedback': "Correct!" if is_correct else f"Incorrect. The correct answer was: {question.correct_answer}",
                'session_id': session_id
            }
        )
        
        if is_correct:
            assessment.score += 20
            assessment.save()

        if assessment.answers.count() >= assessment.questions.count():
            assessment.status = 'completed'
            assessment.save()
            request.user.initial_assessment_completed = True
            request.user.save()
        
        return Response({
            "is_correct": is_correct,
            "feedback": answer.feedback
        })

class QuestionViewSet(viewsets.ModelViewSet):
    queryset = Question.objects.all()
    serializer_class = QuestionSerializer
    permission_classes = [permissions.IsAuthenticated]

class AnswerViewSet(viewsets.ModelViewSet):
    queryset = Answer.objects.all()
    serializer_class = AnswerSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        if self.request.user.is_staff:
            return Answer.objects.all()
        return Answer.objects.filter(user=self.request.user)

class StoryViewSet(viewsets.ModelViewSet):
    queryset = Story.objects.all()
    serializer_class = StorySerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        if self.request.user.is_staff:
            return Story.objects.all()
        return Story.objects.filter(user=self.request.user)

    @action(detail=False, methods=['post'])
    def start_story(self, request):
        title = request.data.get('title')
        if not title:
            return Response({'error': 'Title is required'}, status=status.HTTP_400_BAD_REQUEST)
        story = Story.objects.create(user=request.user, title=title)
        data = StorySerializer(story).data
        data['story_id'] = story.id
        return Response(data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'])
    def complete_story(self, request, pk=None):
        story = self.get_object()
        service = StoryService()
        story = service.analyze_writing(story.id)
        data = StorySerializer(story).data
        data['story_id'] = story.id
        return Response(data)

    @action(detail=False, methods=['get'])
    def progress(self, request):
        story = Story.objects.filter(user=request.user, status='in_progress').first()
        if not story:
            return Response({'message': 'No active story'})
        
        count = story.sentences.count()
        return Response({
            "current_sentence_count": count,
            "max_sentences": 5 - count,
            "story_status": story.status,
            "story_id": story.id,
            "title": story.title,
        })

    @action(detail=False, methods=['get'])
    def comics(self, request):
        comics = Comic.objects.filter(user=request.user)
        return Response(ComicSerializer(comics, many=True).data)

    @action(detail=True, methods=['post'])
    def add_sentence(self, request, pk=None):
        story = self.get_object()
        text = request.data.get('text') or request.data.get('sentence')
        if not text:
            return Response({'error': 'Text is required'}, status=status.HTTP_400_BAD_REQUEST)
        
        service = StoryService()
        sentence = service.add_sentence(story.id, text)
        serializer = SentenceSerializer(sentence)
        # Frontend expects response to have a 'sentence' key or just the data
        return Response({'sentence': serializer.data}, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'])
    def analyze(self, request, pk=None):
        story = self.get_object()
        service = StoryService()
        story = service.analyze_writing(story.id)
        serializer = StorySerializer(story)
        return Response(serializer.data)

class StatsView(generics.RetrieveAPIView):
    permission_classes = [IsAdminUser]
    authentication_classes = [SessionAuthentication, JWTAuthentication]

    def get(self, request, *args, **kwargs):
        service = StoryService()
        stats = service.get_global_stats()
        stats['recent_activity'] = StorySerializer(stats['recent_activity'], many=True).data
        return Response(stats)

class SentenceViewSet(viewsets.ModelViewSet):
    queryset = Sentence.objects.all()
    serializer_class = SentenceSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        if self.request.user.is_staff:
            return Sentence.objects.all()
        return Sentence.objects.filter(story__user=self.request.user)

class ComicViewSet(viewsets.ModelViewSet):
    queryset = Comic.objects.all()
    serializer_class = ComicSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        if self.request.user.is_staff:
            return Comic.objects.all()
        return Comic.objects.filter(user=self.request.user)

class ConfigView(generics.GenericAPIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request, *args, **kwargs):
        from django.conf import settings
        return Response({
            "app_name": getattr(settings, 'APP_DISPLAY_NAME', 'EduPath')
        })

class StudentCompetencyProfileViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = StudentCompetencyProfileSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return StudentCompetencyProfile.objects.filter(student=self.request.user)

class CurriculumPlanViewSet(viewsets.ModelViewSet):
    serializer_class = CurriculumPlanSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return CurriculumPlan.objects.filter(student=self.request.user)

    @action(detail=False, methods=['get'])
    def active(self, request):
        plan = CurriculumPlan.objects.filter(student=request.user, is_active=True).first()
        if not plan:
            return Response({'message': 'No active curriculum plan'}, status=status.HTTP_404_NOT_FOUND)
        return Response(CurriculumPlanSerializer(plan).data)

    @action(detail=False, methods=['post'], url_path='resources/(?P<resource_id>[^/.]+)/complete')
    def complete_resource(self, request, resource_id=None):
        from django.utils import timezone
        resource = CurriculumResource.objects.filter(id=resource_id, plan__student=request.user).first()
        if not resource:
            return Response({'error': 'Resource not found'}, status=status.HTTP_404_NOT_FOUND)
        
        resource.is_completed = True
        resource.completed_at = timezone.now()
        resource.save()
        
        # Check if plan is completed
        plan = resource.plan
        if not plan.resources.filter(is_completed=False).exists():
            plan.is_active = False
            plan.completed_at = timezone.now()
            plan.save()

        return Response(CurriculumResourceSerializer(resource).data)

class AdminStudentScoresView(generics.ListAPIView):
    permission_classes = [IsAdminUser]
    serializer_class = StudentCompetencyProfileSerializer

    def get_queryset(self):
        return StudentCompetencyProfile.objects.all().order_by('student__username', 'strand__display_order')

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        # Group by student
        data = {}
        for profile in queryset:
            student_name = profile.student.username
            if student_name not in data:
                data[student_name] = []
            data[student_name].append(StudentCompetencyProfileSerializer(profile).data)
        
        return Response(data)
