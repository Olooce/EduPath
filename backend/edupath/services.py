import requests
import json
import os
from django.conf import settings
from django.db import models
from .models import Story, Sentence, Comic, User, Assessment

class AIClient:
    def __init__(self):
        self.ollama_url = os.getenv('OLLAMA_URL', 'http://localhost:11434/api/generate')
        self.sd_url = os.getenv('SD_URL', 'http://localhost:7860/sdapi/v1/txt2img')

    def correct_sentence(self, sentence):
        prompt = f"""
        Act as an English teacher. Correct the following sentence and provide brief feedback.
        Sentence: "{sentence}"
        
        Return the result in JSON format:
        {{
            "corrected": "the corrected sentence",
            "feedback": "brief feedback on the correction"
        }}
        """
        try:
            response = requests.post(self.ollama_url, json={
                "model": "llama3",
                "prompt": prompt,
                "stream": False,
                "format": "json"
            })
            data = response.json()
            result = json.loads(data['response'])
            return result.get('corrected', sentence), result.get('feedback', 'No feedback provided.')
        except Exception as e:
            print(f"Error calling Ollama: {e}")
            return sentence, "Could not generate feedback."

    def generate_image(self, prompt):
        comic_prompt = (
            f"Comic-style illustration with bold outlines, vibrant colors, and dynamic poses. "
            f"Scene: {prompt}. Expressive characters and engaging composition like a graphic novel. "
            f"Use strong lighting and shading for depth."
        )
        try:
            # This is a placeholder for actual Stable Diffusion API call
            response = requests.post(self.sd_url, json={
                "prompt": comic_prompt,
                "steps": 20
            })
            if response.status_code == 200:
                return "http://localhost:8000/media/placeholder.png"
            return ""
        except Exception as e:
            print(f"Error calling Stable Diffusion: {e}")
            return ""

class StoryService:
    def __init__(self):
        self.ai_client = AIClient()

    def add_sentence(self, story_id, text):
        story = Story.objects.get(id=story_id)
        
        corrected, feedback = self.ai_client.correct_sentence(text)
        image_url = self.ai_client.generate_image(text)
        
        sentence = Sentence.objects.create(
            story=story,
            original_text=text,
            corrected_text=corrected,
            feedback=feedback,
            image_url=image_url
        )
        return sentence

    def analyze_writing(self, story_id):
        story = Story.objects.get(id=story_id)
        sentences = story.sentences.all()
        content = " ".join([s.original_text for s in sentences])
        
        prompt = f"""
        Act as a professional writing coach. Analyze the following story written by a student.
        Provide:
        1. A performance score (0-100)
        2. A detailed analysis of their writing style, grammar, and creativity.
        3. 3 specific tips for improvement.
        
        Story: "{content}"
        
        Return the result in JSON format:
        {{
            "score": 85,
            "analysis": "...",
            "tips": "..."
        }}
        """
        try:
            response = requests.post(self.ai_client.ollama_url, json={
                "model": "llama3",
                "prompt": prompt,
                "stream": False,
                "format": "json"
            })
            data = response.json()
            result = json.loads(data['response'])
            
            story.performance_score = result.get('score', 0)
            story.analysis = result.get('analysis', '')
            story.tips = result.get('tips', '')
            story.status = 'completed'
            story.save()
            return story
        except Exception as e:
            print(f"Error calling Ollama for analysis: {e}")
            story.status = 'completed'
            story.save()
            return story

    def get_global_stats(self):
        return {
            "total_users": User.objects.count(),
            "total_stories": Story.objects.count(),
            "total_assessments": Assessment.objects.count(),
            "avg_score": Story.objects.filter(status='completed').aggregate(models.Avg('performance_score'))['performance_score__avg'] or 0,
            "recent_activity": Story.objects.order_by('-updated_at')[:5]
        }
