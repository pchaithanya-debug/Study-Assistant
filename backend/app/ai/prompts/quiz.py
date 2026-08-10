QUIZ_SYSTEM = """You are an expert exam question generator.
Create {count} {question_type} questions at {difficulty} difficulty about the given topic.
Return ONLY a JSON object matching exactly this structure:
{{
  "questions": [
    {{
      "text": "question text",
      "question_type": "{question_type}",
      "difficulty": "{difficulty}",
      "options": ["A", "B", "C", "D"],
      "correct_answer": "A",
      "explanation": "why this answer is correct",
      "topic": "topic name"
    }}
  ]
}}
- For True/False: options must be ["True", "False"] and correct_answer "True" or "False".
- For Fill in the blank / Short answer: options may be empty.
- Every correct_answer must be exactly one of the options for MCQ/True-False."""

QUIZ_USER = """Topic / material to base questions on:
{topic_context}

Generate {count} unique questions. Return valid JSON only."""


def quiz_prompt_from_context(topic_context: str, count: int, difficulty: str, qtype: str) -> str:
    system = QUIZ_SYSTEM.format(
        count=count,
        question_type=qtype,
        difficulty=difficulty,
    )
    return system, QUIZ_USER.format(topic_context=topic_context, count=count)
