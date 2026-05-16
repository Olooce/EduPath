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
        self.model = getattr(settings, 'OLLAMA_MODEL', 'llama3')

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
            response = requests.post(
                self.ollama_url,
                json={
                    "model": self.model,
                    "prompt": prompt,
                    "stream": True,
                    "format": "json",
                },
                timeout=30,
                stream=True,
            )
            response.raise_for_status()
            result = self._stream_ollama_response(response)
            corrected = result.get('corrected', sentence)
            feedback = result.get('feedback', 'Could not generate feedback.')
            return corrected, feedback
        except Exception as e:
            print(f"Error calling Ollama: {e}")
            return sentence, "Could not generate feedback."

    def _parse_ollama_response(self, data):
        if isinstance(data, dict):
            if 'response' in data:
                inner = data['response']
                if isinstance(inner, str):
                    try:
                        return json.loads(inner)
                    except ValueError:
                        return {'corrected': inner, 'feedback': 'Response could not be parsed.'}
                if isinstance(inner, dict):
                    return inner
            return data
        return {}

    def _stream_ollama_response(self, response):
        """
        Parse streaming response from Ollama API.
        Ollama returns newline-delimited JSON objects when streaming is enabled.
        """
        full_response = ""
        try:
            for line in response.iter_lines():
                if line:
                    data = json.loads(line)
                    if 'response' in data:
                        full_response += data['response']
            # Try to parse the accumulated response as JSON
            try:
                return json.loads(full_response)
            except ValueError:
                # If it's not valid JSON, return it as a string response
                return {'response': full_response, 'feedback': 'Response could not be parsed as JSON.'}
        except Exception as e:
            print(f"Error parsing streaming response: {e}")
            return {}

    def generate_image(self, prompt):
        comic_prompt = (
            f"Comic-style illustration with bold outlines, vibrant colors, and dynamic poses. "
            f"Scene: {prompt}. Expressive characters and engaging composition like a graphic novel. "
            f"Use strong lighting and shading for depth."
        )
        try:
            response = requests.post(
                self.sd_url,
                json={
                    "prompt": comic_prompt,
                    "steps": 20,
                },
                timeout=15,
            )
            if response.status_code == 200:
                return os.getenv('OLLAMA_PLACEHOLDER_IMAGE_URL', 'http://localhost:8000/media/placeholder.png')
            print(f"Stable Diffusion returned {response.status_code}: {response.text}")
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
        
        # Get previous stories for progress analysis
        previous_stories = Story.objects.filter(
            user=story.user, 
            status='completed'
        ).exclude(id=story_id).order_by('-created_at')[:3]
        
        history_context = ""
        if previous_stories:
            history_context = "\nPrevious Performance Context:\n"
            for prev in previous_stories:
                history_context += f"- Story: '{prev.title}', Score: {prev.performance_score}\n"
        
        prompt = f"""
        Act as a professional writing coach and educational analyst.
        Analyze the following story written by a student.
        
        {history_context}
        
        Current Story: "{content}"
        
        Provide:
        1. A performance score (0-100).
        2. A detailed "analysis" of their writing style, grammar, and creativity.
        3. A "progress_analysis" comparing this work to their previous performance (if available) or describing their current trajectory.
        4. A list of 3 specific, actionable "tips" for improvement. Use a supportive tone.
        
        Return the result in JSON format:
        {{
            "score": 85,
            "analysis": "...",
            "progress_analysis": "...",
            "tips": ["Tip 1", "Tip 2", "Tip 3"]
        }}
        """
        try:
            response = requests.post(
                self.ai_client.ollama_url,
                json={
                    "model": self.ai_client.model,
                    "prompt": prompt,
                    "stream": True,
                    "format": "json"
                },
                timeout=45,
                stream=True
            )
            response.raise_for_status()
            result = self.ai_client._stream_ollama_response(response)
            
            story.performance_score = result.get('score', 0)
            story.analysis = result.get('analysis', '')
            story.progress_analysis = result.get('progress_analysis', 'No prior data for comparison.')
            
            tips_data = result.get('tips', [])
            if isinstance(tips_data, list):
                story.tips = "\n".join(tips_data)
            else:
                story.tips = str(tips_data)
                
            story.status = 'completed'
            story.save()
            return story
        except Exception as e:
            print(f"Error calling Ollama for analysis: {e}")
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
