import re
from typing import Any

PLATFORM_TIPS: dict[str, str] = {
    "Workday": "Workday parses standard single-column text cleanly; avoid tables, floating text boxes, and complex multi-column layouts.",
    "Taleo": "Taleo relies heavily on exact keyword matching. Mirror the exact phrasing used in the job description headings.",
    "Greenhouse": "Greenhouse renders modern clean PDFs well. Ensure bullet points lead with measurable business impact.",
    "Lever": "Lever highlights skills summaries; ensure your top technical competencies are visible in the top third of page 1.",
    "iCIMS": "iCIMS prefers standard headings: Summary, Experience, Skills, Education. Avoid unusual font types or icons.",
    "SuccessFactors": "SAP SuccessFactors prioritizes chronological employment dates and standard degree/credential nomenclature.",
    "General": "Keep formatting clean, avoid graphics/tables in headers, and quantify achievements with metrics (%, $, timelines)."
}


def get_platform_tip(platform: str) -> str:
    """Returns formatting and parsing advice for the selected ATS platform."""
    clean = platform.strip() if platform else "General"
    return PLATFORM_TIPS.get(clean, PLATFORM_TIPS["General"])


def generate_ats_feedback(
    target_ats: str | None,
    match_score: int,
    matched_keywords: list[str],
    missing_keywords: list[str],
    resume_text: str = ""
) -> dict[str, Any]:
    """
    Generate actionable ATS feedback and recommendations tailored to the target ATS.
    """
    target = target_ats.strip() if target_ats and target_ats.strip() else "General"
    platform_tip = get_platform_tip(target)

    # High-level summary based on score tier
    if match_score >= 80:
        summary = "Excellent match. Your resume strongly aligns with the role requirements."
    elif match_score >= 60:
        summary = "Good match. Solid foundation, with a few key keywords missing to clear stricter filters."
    elif match_score >= 40:
        summary = "Moderate alignment. Incorporate missing core competencies to increase interview likelihood."
    else:
        summary = "Low keyword overlap. Tailor your resume specifically to the job description vocabulary before applying."

    # Specific actionable recommendations
    recommendations: list[str] = []

    for kw in missing_keywords[:5]:
        recommendations.append(f"Add '{kw}' to your skills section or bullet points where honestly applicable.")

    if resume_text and not re.search(r"\d", resume_text):
        recommendations.append("Quantify achievements with measurable metrics (e.g. percentages, team sizes, revenue).")

    if resume_text and len(resume_text) > 4000:
        recommendations.append("Resume exceeds recommended length for standard ATS parsing; aim for 1-2 concise pages.")

    recommendations.append("Mirror the exact job title from the posting in your headline or summary.")

    return {
        "platform": target,
        "platform_tip": platform_tip,
        "summary": summary,
        "recommendations": recommendations,
    }

