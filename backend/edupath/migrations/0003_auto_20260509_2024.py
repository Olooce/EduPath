from django.db import migrations

def create_initial_questions(apps, schema_editor):
    Question = apps.get_model('edupath', 'Question')
    questions = [
        {
            "category": "Grammar",
            "question_type": "masked",
            "masked_sentence": "She ___ to the store yesterday.",
            "correct_answer": "went"
        },
        {
            "category": "Punctuation",
            "question_type": "error_correction",
            "error_sentence": "Lets go to the park.",
            "correct_answer": "Let's go to the park."
        },
        {
            "category": "Vocabulary",
            "question_type": "masked",
            "masked_sentence": "The cat is ___ on the mat.",
            "correct_answer": "sitting"
        },
        {
            "category": "Spelling",
            "question_type": "error_correction",
            "error_sentence": "I recieved a gift.",
            "correct_answer": "I received a gift."
        },
        {
            "category": "Syntax",
            "question_type": "masked",
            "masked_sentence": "They are ___ for the exam.",
            "correct_answer": "studying"
        }
    ]
    for q in questions:
        Question.objects.get_or_create(**q)

class Migration(migrations.Migration):
    dependencies = [
        ('edupath', '0002_alter_user_email'), # Or whatever the previous migration was
    ]

    operations = [
        migrations.RunPython(create_initial_questions),
    ]
