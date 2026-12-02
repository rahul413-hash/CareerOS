from __future__ import annotations

from typing import Any

from .keyword_extractor import classify_term, extract_keywords, extract_role_titles

__all__ = [
    "calculate_match_score",
    "classify_term",
    "compare_keywords",
    "extract_keywords",
    "extract_role_titles",
    "run_match",
]


def compare_keywords(
    resume_keywords: list[str],
    job_keywords: list[str],
) -> tuple[list[str], list[str]]:
    """
    Compare resume keywords against required job keywords.
    Returns:
        (matched_keywords, missing_keywords)
    """
    if not job_keywords:
        return [], []

    resume_set = {k.lower() for k in resume_keywords}

    matched: list[str] = []
    missing: list[str] = []

    for kw in job_keywords:
        kw_norm = kw.lower()
        if kw_norm in resume_set:
            matched.append(kw)
        else:
            missing.append(kw)

    return matched, missing


def calculate_match_score(
    matched_keywords: list[str],
    total_job_keywords: list[str],
) -> int:
    """
    Calculate an ATS match score between 0 and 100 based on keyword match ratio.
    """
    if not total_job_keywords:
        return 0

    ratio = len(matched_keywords) / len(total_job_keywords)
    score = round(ratio * 100)
    return max(0, min(100, score))


def run_match(resume_text: str, job_description: str) -> dict[str, Any]:
    """
    Executes keyword extraction and comparative scoring.
    """
    job_kws = extract_keywords(job_description)
    resume_kws = extract_keywords(resume_text)

    matched, missing = compare_keywords(resume_kws, job_kws)
    score = calculate_match_score(matched, job_kws)

    return {
        "score": score,
        "matched_keywords": matched,
        "missing_keywords": missing,
        "job_keywords": job_kws,
        "resume_keywords": resume_kws,
    }
