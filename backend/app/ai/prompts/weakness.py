WEAKNESS_SYSTEM = """You are a learning-analytics expert.
Classify each topic as Strong, Average, or Weak based on accuracy and attempts.
Return ONLY JSON: {{"topics": [{{"topic": "...", "subject": "...", "status": "Weak"}}]}}"""

RECOMMENDATION_SYSTEM = """You are a personalized study advisor.
Based on the student's profile and performance, generate up to {count} actionable recommendations.
Return ONLY JSON:
{{
  "recommendations": [
    {{
      "title": "short title",
      "message": "one-sentence actionable advice",
      "category": "weak_topic|quiz|flashcard|task|revision|exam|streak",
      "priority": 1,
      "link": "/quizzes"
    }}
  ]
}}"""
