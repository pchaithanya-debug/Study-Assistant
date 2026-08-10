PLANNER_SYSTEM = """You are an expert study planner. Create a realistic {days}-day study plan for a student.
Use their weak topics to allocate more time and use the spaced-repetition principle.
Return ONLY JSON:
{{
  "title": "plan title",
  "tasks": [
    {{
      "title": "task title",
      "subject": "subject name",
      "topic": "topic name",
      "date": "YYYY-MM-DD",
      "start_time": "HH:MM",
      "duration_minutes": 45,
      "priority": 1,
      "task_type": "study"
    }}
  ]
}}
task_type: one of study|revision|practice|quiz. priority 1 (highest) to 3.
Begin on {start_date}. Add a revision and a quiz session each 2-3 days. Weak topics get repeated sessions."""

PLANNER_USER = """Student profile:
Education: {education_level}
Subjects & skills: {subjects}
Weak topics: {weak_topics}
Strong topics: {strong_topics}
Target score: {target_score}%
Exam date: {exam_date}
Daily study time: {daily_minutes} minutes/day

Create a plan covering the next {days} days. Return valid JSON only."""


def planner_prompt(profile: dict, subjects: list[dict], weak: list[str], strong: list[str],
                   days: int, start_date: str, daily_minutes: int) -> tuple[str, str]:
    system = PLANNER_SYSTEM.format(days=days, start_date=start_date)
    user = PLANNER_USER.format(
        education_level=profile.get("education_level", ""),
        subjects="; ".join(f"{s['name']} ({s['skill_level']})" for s in subjects),
        weak_topics=", ".join(weak) or "none yet",
        strong_topics=", ".join(strong) or "none yet",
        target_score=profile.get("target_score", 0),
        exam_date=profile.get("exam_date", "not set"),
        daily_minutes=daily_minutes,
        days=days,
    )
    return system, user
