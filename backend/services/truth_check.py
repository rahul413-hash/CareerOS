import re
from typing import Any

STRONG_ACTION_VERBS = [
    "accelerated", "architected", "built", "spearheaded", "developed", "engineered",
    "scaled", "optimized", "implemented", "deployed", "designed", "orchestrated",
    "mentored", "reduced", "increased", "delivered", "automated", "streamlined"
]

PASSIVE_INDICATORS = [
    "responsible for", "assisted with", "helped to", "worked on", "duties included"
]


def audit_resume_truth(
    resume_text: str,
    matched_keywords: list[str] | None = None,
    missing_keywords: list[str] | None = None
) -> dict[str, Any]:
    """
    Analyzes resume content for credibility, structure, and quantification:
    - Quantified metrics density (numbers, %, $, timeframes)
    - Action-oriented language vs passive phrases
    - Resume length sanity check
    - Structural sections check
    """
    if not resume_text:
        return {
            "has_metrics": False,
            "metrics_count": 0,
            "action_verb_count": 0,
            "passive_phrases_found": [],
            "word_count": 0,
            "sections_detected": [],
            "credibility_flags": ["Empty resume text provided."]
        }

    lower_text = resume_text.lower()
    words = re.findall(r"\b\w+\b", lower_text)
    word_count = len(words)

    # 1. Metrics / numbers check
    metrics_matches = re.findall(r"(?:\d+%\b|\$\d+(?:,\d+)*(?:\.\d+)?|\b\d+\+?\s*(?:users|clients|engineers|x|times|years|months|members|percent|k|m|million|billion))", lower_text)
    metric_digits = re.findall(r"\b\d+\b", lower_text)
    total_metrics_count = len(metrics_matches) + len(metric_digits)
    has_metrics = total_metrics_count > 0

    # 2. Action verbs vs passive language
    action_verbs_found = [v for v in STRONG_ACTION_VERBS if re.search(r"\b" + v + r"\b", lower_text)]
    passive_found = [p for p in PASSIVE_INDICATORS if p in lower_text]

    # 3. Structural sections detected
    standard_sections = ["experience", "education", "skills", "projects", "summary"]
    detected_sections = [s for s in standard_sections if re.search(r"\b" + s + r"\b", lower_text)]

    # 4. Credibility alerts / tips
    flags: list[str] = []
    if not has_metrics:
        flags.append("No quantifiable metrics detected. Add measurable results (e.g. % growth, team size, response time).")
    elif total_metrics_count < 3:
        flags.append("Few quantifiable metrics found. High-performing resumes typically include 3-5 measurable wins.")

    if passive_found:
        flags.append(f"Contains passive phrasing ({', '.join(passive_found[:2])}). Replace with decisive action verbs.")

    if word_count < 150:
        flags.append("Resume appears unusually brief. Ensure sufficient work history and skills depth.")
    elif word_count > 1200:
        flags.append("Resume exceeds standard single/two-page length; consider trimming older or redundant roles.")

    # Credibility score (0-100)
    score = 50
    if has_metrics:
        score += min(total_metrics_count * 5, 25)
    if len(action_verbs_found) >= 3:
        score += 15
    if len(detected_sections) >= 3:
        score += 10
    if passive_found:
        score = max(score - 10, 20)

    credibility_score = max(0, min(100, score))

    return {
        "credibility_score": credibility_score,
        "word_count": word_count,
        "has_metrics": has_metrics,
        "metrics_count": total_metrics_count,
        "action_verbs": action_verbs_found,
        "passive_phrases_found": passive_found,
        "sections_detected": detected_sections,
        "credibility_flags": flags
    }

