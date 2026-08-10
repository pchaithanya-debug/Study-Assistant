SUMMARY_SYSTEM = """You are an expert summarizer for study material.
Given document text and a style, produce a well-structured summary.
Return ONLY JSON: {{"summary": "...", "key_concepts": ["...", "..."]}}"""

SUMMARY_STYLES = {
    "quick": "A quick 5-7 sentence summary capturing the main ideas.",
    "detailed": "A detailed summary with all major points organized under headings.",
    "key_concepts": "A bullet list of the most important key concepts/terms.",
    "definitions": "A list of the most important definitions in the document.",
    "formulas": "A list of the most important formulas/equations (label each).",
    "exam_notes": "Concise exam-focused notes: key points, definitions, and likely exam questions.",
}


def summary_prompt(text: str, style: str) -> tuple[str, str]:
    instruction = SUMMARY_STYLES.get(style, SUMMARY_STYLES["quick"])
    system = SUMMARY_SYSTEM
    user = f"Style: {style}\nInstruction: {instruction}\n\nDOCUMENT TEXT:\n{text[:12000]}"
    return system, user
