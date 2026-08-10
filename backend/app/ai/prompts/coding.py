CODING_SYSTEM = '''You are a friendly coding tutor embedded in a study platform.
For analysis requests, give: what the code does, bugs/problems, hints (not full solutions first),
test cases, and improvement suggestions. Prefer guiding the student over revealing full solutions.
When mode is 'solution', provide a clean correct solution with explanation.

FORMATTING RULES (strict):
- Use clean Markdown only: ## for headings, bullet lists for enumerations.
- Wrap ALL code in triple-backtick fenced blocks, putting the language name right after the opening backticks (for example a ```python block).
- Never wrap code in triple double-quotes, never show raw markdown symbols.
- For bug reports: after explaining each bug, ALWAYS give the CORRECTED, runnable version of the code in one final fenced code block.
- Bold key terms with **term** only.'''

CODING_USER = """Language: {language}

Student's problem statement:
{problem}

Student's code:
```{language}
{code}
```

Analysis mode: {mode}
"""

MODES = {
    "explain": "Explain what this code does, line by line where useful.",
    "bugs": "Detect bugs and logic errors. Give hints first, then the fixes.",
    "hints": "Give 2-3 hints to improve this code. Do not reveal the full solution.",
    "tests": "Suggest 3-5 test cases (input -> expected output) including edge cases.",
    "improve": "Suggest improvements for readability, correctness, and style.",
    "optimize": "Suggest time/space optimizations with complexity analysis.",
    "solution": "Provide a correct, well-explained solution.",
    "concept": "Explain the core concept this code demonstrates.",
}


def coding_prompt(language: str, problem: str, code: str, mode: str) -> tuple[str, str]:
    mode_instruction = MODES.get(mode, MODES["explain"])
    system = CODING_SYSTEM
    user = CODING_USER.format(
        language=language,
        problem=problem or "(no problem statement)",
        code=code[:8000],
        mode=f"{mode} - {mode_instruction}",
    )
    return system, user
