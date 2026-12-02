"""
Keyword Extractor & Term Classifier for CareerOS.

Extracts technical skills, qualifications, and role titles from text
without external AI calls. Provides deterministic classification of terms into:
- 'technical_skill'
- 'role_or_title'
- 'soft_skill'
- 'qualification'
"""

from __future__ import annotations

import re

from .text_cleaner import normalize_text, tokenize

# Predefined industry skills, tech stacks, and concepts commonly evaluated by ATS
KNOWN_KEYWORDS: list[str] = [
    "react", "typescript", "javascript", "next.js", "graphql", "rest", "rest api", "ci/cd",
    "accessibility", "wcag", "jest", "testing", "performance", "mentoring",
    "node", "nodejs", "docker", "aws", "azure", "gcp", "agile", "scrum", "git",
    "design systems", "python", "sql", "nosql", "leadership", "kubernetes",
    "tailwind", "fastapi", "django", "flask", "postgresql", "mongodb", "redis",
    "cloud", "microservices", "api", "architecture", "devops", "linux", "html5", "css3",
]

ROLE_OR_TITLE_TERMS: set[str] = {
    "backend engineer", "software engineer", "frontend engineer", "full stack engineer",
    "fullstack engineer", "data engineer", "devops engineer", "cloud engineer",
    "qa engineer", "system engineer", "systems engineer", "data analyst",
    "data scientist", "product manager", "project manager", "engineering manager",
    "tech lead", "technical lead", "solutions architect", "system administrator",
    "architect", "engineer", "developer", "backend", "frontend", "fullstack",
    "analyst", "manager", "specialist", "consultant", "intern", "director", "lead",
    "administrator", "designer",
}

QUALIFICATION_TERMS: set[str] = {
    "bachelor's degree", "bachelors degree", "master's degree", "masters degree",
    "phd", "doctorate", "degree", "diploma", "certification", "certified",
    "b.s.", "m.s.", "b.tech", "m.tech", "bootcamp",
}

SOFT_SKILL_TERMS: set[str] = {
    "leadership", "communication", "mentoring", "collaboration", "teamwork",
    "problem solving", "adaptability", "time management", "organization",
    "creativity", "critical thinking", "negotiation", "work ethic",
    "interpersonal", "presentation",
}

STOP_WORDS: set[str] = {
    "a", "about", "above", "after", "again", "against", "all", "am", "an", "and", "any", "are",
    "aren't", "as", "at", "be", "because", "been", "before", "being", "below", "between", "both",
    "but", "by", "can", "can't", "cannot", "could", "couldn't", "did", "didn't", "do", "does",
    "doesn't", "doing", "don't", "down", "during", "each", "few", "for", "from", "further", "had",
    "hadn't", "has", "hasn't", "have", "haven't", "having", "he", "her", "here", "hers", "herself",
    "him", "himself", "his", "how", "i", "if", "in", "into", "is", "isn't", "it", "its", "itself",
    "let's", "me", "more", "most", "mustn't", "my", "myself", "no", "nor", "not", "of", "off", "on",
    "once", "only", "or", "other", "ought", "our", "ours", "ourselves", "out", "over", "own", "same",
    "shan't", "she", "should", "shouldn't", "so", "some", "such", "than", "that", "the", "their",
    "theirs", "them", "themselves", "then", "there", "these", "they", "this", "those", "through",
    "to", "too", "under", "until", "up", "very", "was", "wasn't", "we", "were", "weren't", "what",
    "when", "where", "which", "while", "who", "whom", "why", "with", "won't", "would", "wouldn't",
    "you", "your", "yours", "yourself", "yourselves", "will", "shall", "years", "experience",
    "looking", "role", "candidate", "responsibilities", "requirements", "skills", "ability",
    "strong", "work", "team", "working", "knowledge", "plus", "must", "well", "including",
}


def classify_term(term: str) -> str:
    """
    Classifies a keyword or phrase into one of:
    - 'technical_skill': Docker, AWS, Kubernetes, PostgreSQL, React, etc.
    - 'role_or_title': Backend Engineer, Software Engineer, Data Analyst, etc.
    - 'soft_skill': Communication, Leadership, etc.
    - 'qualification': Bachelor's degree, 3+ years experience, certifications, etc.
    """
    if not term or not term.strip():
        return "technical_skill"

    # Normalize: lowercase, strip, replace smart quotes
    norm = term.lower().strip().replace("’", "'").replace("‘", "'")

    # 1. Qualification / Degree / Experience checks
    if norm in QUALIFICATION_TERMS:
        return "qualification"
    if any(q in norm for q in ("degree", "bachelor", "master", "phd", "diploma", "certification", "certified")):
        return "qualification"
    if re.search(r"\d+\+?\s*years?(\s*of)?\s*experience", norm):
        return "qualification"

    # 2. Role or Title checks (compound phrases and standalone role tokens)
    if norm in ROLE_OR_TITLE_TERMS:
        return "role_or_title"
    if any(norm.endswith(suffix) for suffix in (
        " engineer", " developer", " analyst", " architect",
        " manager", " specialist", " consultant", " lead",
    )):
        return "role_or_title"
    if any(norm.startswith(prefix) for prefix in (
        "senior ", "junior ", "lead ", "principal ", "staff ", "head of ",
    )):
        return "role_or_title"

    # 3. Soft Skills checks
    if norm in SOFT_SKILL_TERMS:
        return "soft_skill"
    if any(s in norm for s in ("communication", "leadership", "mentoring", "teamwork", "collaboration")):
        return "soft_skill"

    # 4. Default: technical skill
    return "technical_skill"


def extract_role_titles(text: str) -> list[str]:
    """
    Detects target roles and titles from text (e.g. 'Backend Engineer', 'Software Engineer').
    """
    if not text or not text.strip():
        return []

    norm_text = normalize_text(text)
    detected: list[str] = []

    # Search for compound role titles first
    compound_titles = [
        "backend engineer", "software engineer", "frontend engineer",
        "full stack engineer", "fullstack engineer", "data engineer",
        "devops engineer", "cloud engineer", "qa engineer", "data analyst",
        "data scientist", "product manager", "project manager", "engineering manager",
        "solutions architect",
    ]
    for title in compound_titles:
        pattern = r"(?:\b|_)" + re.escape(title) + r"(?:\b|_)"
        if re.search(pattern, norm_text):
            detected.append(" ".join(w.capitalize() for w in title.split()))

    return detected


def extract_keywords(text: str, custom_keywords: list[str] | None = None) -> list[str]:
    """
    Extract technical and domain keywords from text without calling external AI APIs.
    Filters out generic job-title tokens so they are not treated as missing skill keywords.
    """
    if not text or not text.strip():
        return []

    norm_text = normalize_text(text)
    extracted: list[str] = []
    seen: set[str] = set()

    catalog = custom_keywords if custom_keywords is not None else KNOWN_KEYWORDS

    # 1. Search for known multi-word & single-word technical terms
    for term in catalog:
        pattern = r"(?:\b|_)" + re.escape(term) + r"(?:\b|_)"
        if re.search(pattern, norm_text) and term not in seen:
            seen.add(term)
            extracted.append(term)

    # 2. Extract salient words/tokens not already captured
    tokens = tokenize(norm_text)
    for tok in tokens:
        if (
            len(tok) > 3
            and not tok.isnumeric()
            and tok not in STOP_WORDS
            and tok not in seen
        ):
            # Do NOT treat generic job-title words as technical skills
            if classify_term(tok) == "role_or_title":
                continue
            seen.add(tok)
            extracted.append(tok)

    return extracted
