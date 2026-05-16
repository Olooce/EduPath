from django.db import models
from django.contrib.auth.models import AbstractUser

class User(AbstractUser):
    ROLE_CHOICES = [
        ('student', 'Student'),
        ('teacher', 'Teacher'),
        ('admin', 'Administrator'),
    ]
    email = models.EmailField(unique=True)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='student')
    initial_assessment_completed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    USERNAME_FIELD = 'username'
    REQUIRED_FIELDS = ['email']

class Assessment(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('completed', 'Completed'),
    ]
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='assessments')
    session_id = models.CharField(max_length=255, unique=True)
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True, null=True)
    score = models.IntegerField(default=0)
    category = models.CharField(max_length=100)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    current_question_index = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.title} - {self.user.username}"

class Strand(models.Model):
    name = models.CharField(max_length=255)
    code = models.CharField(max_length=50, unique=True)
    subject = models.CharField(max_length=100)
    description = models.TextField(blank=True, null=True)
    display_order = models.IntegerField(default=0)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.name} ({self.code})"

class SubStrand(models.Model):
    name = models.CharField(max_length=255)
    code = models.CharField(max_length=50, unique=True)
    parent_strand = models.ForeignKey(Strand, on_delete=models.CASCADE, related_name='substrands')
    description = models.TextField(blank=True, null=True)
    display_order = models.IntegerField(default=0)

    def __str__(self):
        return f"{self.name} ({self.code})"

class Question(models.Model):
    TYPE_CHOICES = [
        ('masked', 'Masked'),
        ('error_correction', 'Error Correction'),
    ]
    category = models.CharField(max_length=100)
    question_type = models.CharField(max_length=20, choices=TYPE_CHOICES)
    masked_sentence = models.TextField(blank=True, null=True)
    error_sentence = models.TextField(blank=True, null=True)
    correct_answer = models.TextField()
    assessments = models.ManyToManyField(Assessment, related_name='questions')
    strand = models.ForeignKey(Strand, on_delete=models.SET_NULL, null=True, blank=True, related_name='questions')

    def __str__(self):
        return f"{self.category} - {self.question_type}"

class StudentCompetencyProfile(models.Model):
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='competency_profiles')
    strand = models.ForeignKey(Strand, on_delete=models.CASCADE)
    score = models.FloatField(default=0.0) # 0-100
    confidence_count = models.IntegerField(default=0)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('student', 'strand')

class CurriculumPlan(models.Model):
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='curriculum_plans')
    strands_targeted = models.ManyToManyField(Strand)
    ai_rationale = models.TextField()
    baseline_avg_score = models.FloatField()
    post_completion_score = models.FloatField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

class CurriculumResource(models.Model):
    plan = models.ForeignKey(CurriculumPlan, on_delete=models.CASCADE, related_name='resources')
    sub_strand = models.ForeignKey(SubStrand, on_delete=models.CASCADE)
    title = models.CharField(max_length=255)
    content_type = models.CharField(max_length=50) # exercise, reading, quiz
    content = models.TextField()
    is_completed = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)
    display_order = models.IntegerField(default=0)

class Answer(models.Model):
    assessment = models.ForeignKey(Assessment, on_delete=models.CASCADE, related_name='answers')
    session_id = models.CharField(max_length=255)
    question = models.ForeignKey(Question, on_delete=models.CASCADE)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    answer_text = models.TextField()
    is_correct = models.BooleanField(default=False)
    feedback = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

class Story(models.Model):
    STATUS_CHOICES = [
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
    ]
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='stories')
    title = models.CharField(max_length=255)
    content = models.TextField()
    performance_score = models.IntegerField(default=0)
    analysis = models.TextField(blank=True, null=True)
    tips = models.TextField(blank=True, null=True)
    progress_analysis = models.TextField(blank=True, null=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='in_progress')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.title

class Sentence(models.Model):
    story = models.ForeignKey(Story, on_delete=models.CASCADE, related_name='sentences')
    original_text = models.TextField()
    corrected_text = models.TextField()
    feedback = models.TextField(blank=True, null=True)
    image_url = models.URLField(max_length=1024, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

class Comic(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='comics')
    story = models.ForeignKey(Story, on_delete=models.CASCADE, related_name='comics')
    title = models.CharField(max_length=255)
    thumbnail = models.URLField(max_length=1024, blank=True, null=True)
    view_url = models.URLField(max_length=1024, blank=True, null=True)
    download_url = models.URLField(max_length=1024, blank=True, null=True)
    done_on = models.DateTimeField(auto_now_add=True)
