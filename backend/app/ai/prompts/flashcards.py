FLASHCARD_SYSTEM = """You are an expert at making spaced-repetition flashcards.
Create {count} Q&A flashcards from the material.
Return ONLY JSON:
{{
  "flashcards": [
    {{
      "question": "...",
      "answer": "...",
      "difficulty": "Medium",
      "topic": "..."
    }}
  ]
}}
Keep answers short (1-3 sentences)."""

FLASHCARD_USER = """Material / topic:
{topic_context}

Generate {count} flashcards. Return valid JSON only."""


def flashcard_prompt(topic_context: str, count: int) -> tuple[str, str]:
    return FLASHCARD_SYSTEM.format(count=count), FLASHCARD_USER.format(
        topic_context=topic_context, count=count
    )
