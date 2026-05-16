from rest_framework import serializers
from .models import (
    User, Assessment, Question, Answer, Story, Sentence, Comic,
    Strand, SubStrand, StudentCompetencyProfile, CurriculumPlan, CurriculumResource
)

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'password', 'role', 'first_name', 'last_name', 'initial_assessment_completed', 'created_at']
        extra_kwargs = {
            'password': {'write_only': True},
            'username': {'required': False} # We can generate it from email if missing
        }

class StrandSerializer(serializers.ModelSerializer):
    class Meta:
        model = Strand
        fields = '__all__'

class SubStrandSerializer(serializers.ModelSerializer):
    class Meta:
        model = SubStrand
        fields = '__all__'

class QuestionSerializer(serializers.ModelSerializer):
    strand_details = StrandSerializer(source='strand', read_only=True)
    class Meta:
        model = Question
        fields = '__all__'

class AnswerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Answer
        fields = '__all__'

class AssessmentSerializer(serializers.ModelSerializer):
    questions = QuestionSerializer(many=True, read_only=True)
    answers = AnswerSerializer(many=True, read_only=True)
    
    class Meta:
        model = Assessment
        fields = '__all__'

class SentenceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Sentence
        fields = '__all__'

class StorySerializer(serializers.ModelSerializer):
    sentences = SentenceSerializer(many=True, read_only=True)
    tips = serializers.SerializerMethodField()
    story_id = serializers.ReadOnlyField(source='id')
    
    class Meta:
        model = Story
        fields = '__all__'

    def get_tips(self, obj):
        if not obj.tips:
            return []
        # Split by newline and filter out empty strings
        return [tip.strip() for tip in obj.tips.split('\n') if tip.strip()]

class ComicSerializer(serializers.ModelSerializer):
    class Meta:
        model = Comic
        fields = '__all__'

class StudentCompetencyProfileSerializer(serializers.ModelSerializer):
    strand_name = serializers.ReadOnlyField(source='strand.name')
    strand_code = serializers.ReadOnlyField(source='strand.code')
    
    class Meta:
        model = StudentCompetencyProfile
        fields = '__all__'

class CurriculumResourceSerializer(serializers.ModelSerializer):
    sub_strand_name = serializers.ReadOnlyField(source='sub_strand.name')
    
    class Meta:
        model = CurriculumResource
        fields = '__all__'

class CurriculumPlanSerializer(serializers.ModelSerializer):
    resources = CurriculumResourceSerializer(many=True, read_only=True)
    targeted_strands_details = StrandSerializer(source='strands_targeted', many=True, read_only=True)
    
    class Meta:
        model = CurriculumPlan
        fields = '__all__'
