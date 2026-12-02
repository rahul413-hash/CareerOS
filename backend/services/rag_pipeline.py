"""
RAG Pipeline Orchestrator for CareerOS.

Coordinates:
1. Authoritative deterministic keyword matcher (services.match_engine)
2. FTS5 BM25 retrieval of relevant ATS knowledge chunks (top_k as maximum)
3. Deterministic grounded advice synthesis citing retrieved chunks and user text
"""

from __future__ import annotations

import sqlite3
from typing import Any

from .keyword_extractor import classify_term, extract_role_titles
from .match_engine import run_match
from .retrieval_service import search_knowledge_base

# Industry terms that actually possess common useful acronym / expanded-form equivalents
USEFUL_ACRONYMS: dict[str, str] = {
    "aws": "Amazon Web Services (AWS)",
    "amazon web services": "AWS (Amazon Web Services)",
    "ci/cd": "Continuous Integration / Continuous Deployment (CI/CD)",
    "continuous integration": "CI/CD (Continuous Integration / Continuous Deployment)",
    "gcp": "Google Cloud Platform (GCP)",
    "google cloud platform": "GCP (Google Cloud Platform)",
    "k8s": "Kubernetes (K8s)",
    "kubernetes": "Kubernetes (K8s)",
    "rest": "REST APIs (Representational State Transfer)",
    "rest api": "REST APIs (Representational State Transfer)",
    "ui/ux": "UI/UX (User Interface / User Experience)",
    "tdd": "TDD (Test-Driven Development)",
    "ai/ml": "AI/ML (Artificial Intelligence / Machine Learning)",
    "iam": "IAM (Identity and Access Management)",
    "sdk": "SDK (Software Development Kit)",
}


def identify_keyword_evidence(
    resume_text: str,
    missing_keywords: list[str],
) -> dict[str, list[str]]:
    """
    Distinguishes missing keywords based on whether partial lexical or conceptual
    evidence exists in the resume text.

    Returns:
        {
            "evidenced_or_related": [...],
            "unsupported": [...]
        }
    """
    resume_lower = resume_text.lower()
    evidenced: list[str] = []
    unsupported: list[str] = []

    for kw in missing_keywords:
        kw_clean = kw.lower().strip()
        stem = kw_clean[:4] if len(kw_clean) >= 4 else kw_clean
        if stem and stem in resume_lower:
            evidenced.append(kw)
        else:
            unsupported.append(kw)

    return {
        "evidenced_or_related": evidenced,
        "unsupported": unsupported,
    }


def synthesize_grounded_guidance(
    resume_text: str,
    job_description: str,
    matched_keywords: list[str],
    missing_keywords: list[str],
    retrieved_chunks: list[dict[str, Any]],
    target_ats: str = "General",
) -> list[dict[str, Any]]:
    """
    Synthesize advice strictly grounded in retrieved knowledge chunks and user input.

    Rules enforced:
    - Every advice item must cite a valid chunk_id, quote/paraphrase, and user trigger.
    - If no relevant chunk exists, returns 'Not enough verified guidance available for this recommendation.'
    - Classifies terms: technical_skill, role_or_title, soft_skill, qualification.
    - Unevidenced technical skills are grouped into one clear item: do NOT add without real experience.
    - Does NOT tell users to 'add backend' or 'add engineer'.
    - Only applies acronym rule to terms with real useful acronyms (e.g. AWS, CI/CD).
    """
    if not retrieved_chunks:
        return [
            {
                "category": "No action recommended",
                "recommendation": "Not enough verified guidance available for this recommendation.",
                "cited_chunk_id": "NONE",
                "chunk_quote_or_paraphrase": "",
                "user_input_trigger": "No relevant knowledge chunks retrieved for the given query.",
            }
        ]

    chunk_map = {c["chunk_id"]: c for c in retrieved_chunks}
    advice_items: list[dict[str, Any]] = []

    # 1. Classify missing terms into distinct categories
    tech_missing: list[str] = []
    qual_missing: list[str] = []
    role_missing: list[str] = []

    for kw in missing_keywords:
        c_type = classify_term(kw)
        if c_type == "technical_skill":
            tech_missing.append(kw)
        elif c_type == "qualification":
            qual_missing.append(kw)
        elif c_type == "role_or_title":
            role_missing.append(kw)

    align_chunk = (
        chunk_map.get("CHUNK-ALIGN-TAILORING-08")
        or chunk_map.get("CHUNK-ALIGN-HONESTY-05")
    )

    # 2. Potentially relevant missing technical skills (Grouped & Non-repetitive)
    if align_chunk and tech_missing:
        evidence = identify_keyword_evidence(resume_text, tech_missing)
        unsupported = evidence["unsupported"]
        evidenced = evidence["evidenced_or_related"]

        if unsupported:
            tech_str = ", ".join(t.upper() if len(t) <= 3 else t.title() for t in unsupported)
            advice_items.append(
                {
                    "category": "Potentially relevant missing technical skills",
                    "recommendation": (
                        f"For missing technical skills ({tech_str}): Do not add these unless you have real "
                        "experience with them. Consider gaining evidence through a project, course, "
                        "or work experience."
                    ),
                    "cited_chunk_id": align_chunk["chunk_id"],
                    "chunk_quote_or_paraphrase": (
                        "When you identify missing keywords from a job posting, only add those for "
                        "which you have verifiable experience. If a missing keyword represents a skill "
                        "you lack, do not add it to your resume; instead, consider acquiring hands-on practice."
                    ),
                    "user_input_trigger": f"Missing technical skills without resume evidence: {unsupported}",
                }
            )

        if evidenced:
            ev_str = ", ".join(t.upper() if len(t) <= 3 else t.title() for t in evidenced)
            advice_items.append(
                {
                    "category": "Potentially relevant missing technical skills",
                    "recommendation": (
                        f"You have related context for technical skills ({ev_str}). Explicitly reference these "
                        "in your experience descriptions where you have genuine hands-on experience."
                    ),
                    "cited_chunk_id": align_chunk["chunk_id"],
                    "chunk_quote_or_paraphrase": (
                        "Align your resume with the job description by highlighting genuine matching "
                        "skills and technologies you have actually worked with."
                    ),
                    "user_input_trigger": f"Missing technical skills with partial resume context: {evidenced}",
                }
            )

    # 3. Role/title alignment (Never advise to add 'backend' or 'engineer' as raw skill keywords)
    detected_roles = extract_role_titles(job_description)
    if not detected_roles and role_missing:
        detected_roles = [" ".join(w.capitalize() for w in r.split()) for r in role_missing]

    headings_chunk = chunk_map.get("CHUNK-FORMAT-HEADINGS-02") or chunk_map.get("CHUNK-FORMAT-LAYOUT-01")
    if detected_roles and headings_chunk:
        role_name = detected_roles[0]
        advice_items.append(
            {
                "category": "Role/title alignment",
                "recommendation": (
                    f"The job posting specifies the target role '{role_name}'. Align your professional summary "
                    "and headline with this target role without treating job titles as keyword-stuffing tokens."
                ),
                "cited_chunk_id": headings_chunk["chunk_id"],
                "chunk_quote_or_paraphrase": (
                    "Use clear, conventional section headings such as 'Work Experience', 'Education', 'Skills', "
                    "and 'Summary'... prevent the parser from categorizing information correctly."
                ),
                "user_input_trigger": f"Target role detected in job posting: '{role_name}'",
            }
        )

    # 4. Qualification requirements
    if qual_missing and align_chunk:
        qual_str = ", ".join(qual_missing)
        advice_items.append(
            {
                "category": "Qualification requirements",
                "recommendation": (
                    f"Verify that qualification requirements ({qual_str}) are accurately stated in your "
                    "Education or Summary section."
                ),
                "cited_chunk_id": align_chunk["chunk_id"],
                "chunk_quote_or_paraphrase": (
                    "Align your resume with the job description by highlighting genuine matching "
                    "skills and technologies you have actually worked with."
                ),
                "user_input_trigger": f"Job qualifications identified: {qual_missing}",
            }
        )

    # 5. Machine-Readable Layout
    format_chunk = (
        chunk_map.get("CHUNK-FORMAT-LAYOUT-01")
        or chunk_map.get("CHUNK-FORMAT-ELEMENTS-04")
    )
    if format_chunk:
        advice_items.append(
            {
                "category": "Machine-Readable Layout",
                "recommendation": (
                    "Use a simple, single-column, machine-readable layout. Avoid complex tables, "
                    "text boxes, graphics, headers, and footers where possible."
                ),
                "cited_chunk_id": format_chunk["chunk_id"],
                "chunk_quote_or_paraphrase": (
                    "Use a simple, single-column, machine-readable layout. Complex multi-column "
                    "templates can disrupt parsing order and cause sections to be merged or misread."
                ),
                "user_input_trigger": f"Target platform '{target_ats}' layout formatting audit",
            }
        )

    # 6. Terminology & Acronyms: ONLY if matched terms have useful acronym equivalents (e.g. AWS, CI/CD)
    acronym_chunk = chunk_map.get("CHUNK-KEYWORD-ACRONYMS-10")
    matched_acronyms = [k for k in matched_keywords if k.lower() in USEFUL_ACRONYMS]
    if acronym_chunk and matched_acronyms:
        examples = [USEFUL_ACRONYMS[k.lower()] for k in matched_acronyms[:2]]
        advice_items.append(
            {
                "category": "Terminology & Acronyms",
                "recommendation": (
                    f"For recognized abbreviations ({', '.join(examples)}), use both common acronym and "
                    "expanded forms where natural to maximize recognition across search filters."
                ),
                "cited_chunk_id": acronym_chunk["chunk_id"],
                "chunk_quote_or_paraphrase": (
                    "Use both common acronym and expanded forms where natural (e.g., 'Amazon Web Services (AWS)'). "
                    "This ensures that whether an automated filter or human recruiter searches for either form, "
                    "the match is recognized."
                ),
                "user_input_trigger": f"Matched skills with standard acronym expansions: {matched_acronyms}",
            }
        )

    # Fallback if no specific rule applied
    if not advice_items:
        first_chunk = retrieved_chunks[0]
        advice_items.append(
            {
                "category": "No action recommended",
                "recommendation": f"Follow verified guidance: {first_chunk['title']}.",
                "cited_chunk_id": first_chunk["chunk_id"],
                "chunk_quote_or_paraphrase": first_chunk["content"],
                "user_input_trigger": f"Retrieved knowledge chunk {first_chunk['chunk_id']}",
            }
        )

    return advice_items


def execute_rag_pipeline(
    resume_text: str,
    job_description: str,
    target_ats: str | None = "General",
    top_k: int = 4,
    conn: sqlite3.Connection | None = None,
    ai_provider: Any = None,
) -> dict[str, Any]:
    """
    Full RAG pipeline execution:
    1. Deterministic keyword matching (authoritative).
    2. Retrieval of top_k relevant chunks (maximum limit).
    3. Grounded guidance synthesis via active AIProvider (deterministic by default).
    """
    ats_platform = (target_ats or "General").strip()

    # 1. Authoritative deterministic keyword matcher
    match_result = run_match(resume_text=resume_text, job_description=job_description)
    match_score: int = match_result["score"]
    matched_kws: list[str] = match_result["matched_keywords"]
    missing_kws: list[str] = match_result["missing_keywords"]

    # 2. Formulate targeted retrieval query from technical missing skills and ATS platform
    query_parts: list[str] = []
    if missing_kws:
        query_parts.extend(missing_kws[:5])
        query_parts.extend(["missing", "keywords", "tailoring"])
    if ats_platform and ats_platform.lower() != "general":
        query_parts.append(ats_platform)
    query_parts.extend(["layout", "formatting", "headings"])
    search_query = " ".join(query_parts)

    # 3. Retrieve chunks using SQLite FTS5 BM25 (top_k is maximum)
    retrieved = search_knowledge_base(
        query=search_query,
        target_ats=ats_platform,
        top_k=top_k,
        conn=conn,
    )

    # If no usable chunks retrieved, immediately skip model generation and return deterministic guidance
    if not retrieved:
        from .ai_provider import GroundedLocalProvider

        fallback_p = GroundedLocalProvider()
        guidance = fallback_p.generate_grounded_guidance(
            resume_text=resume_text,
            job_description=job_description,
            matched_keywords=matched_kws,
            missing_keywords=missing_kws,
            retrieved_chunks=[],
            target_ats=ats_platform,
        )
        return {
            "match_score": match_score,
            "matched_keywords": matched_kws,
            "missing_keywords": missing_kws,
            "retrieved_chunks": [],
            "grounded_guidance": guidance,
            "grounding_metadata": {
                "total_chunks_retrieved": 0,
                "top_k_requested": top_k,
                "strictly_grounded": True,
                "grounding_status": "empty_retrieval_deterministic_guidance",
                "provider_used": "GroundedLocalProvider (Zero Chunks Retrieved)",
                "fallback_reason": "empty_retrieval_model_skipped",
                "external_ai_connected": False,
                "authoritative_matcher": "services.match_engine",
            },
        }

    # 4. Generate grounded guidance via active provider
    from .ai_provider import get_ai_provider

    provider = ai_provider or get_ai_provider()
    guidance, provider_meta = provider.generate_grounded_guidance_with_meta(
        resume_text=resume_text,
        job_description=job_description,
        matched_keywords=matched_kws,
        missing_keywords=missing_kws,
        retrieved_chunks=retrieved,
        target_ats=ats_platform,
    )

    grounding_metadata: dict[str, Any] = {
        "total_chunks_retrieved": len(retrieved),
        "top_k_requested": top_k,
        "strictly_grounded": provider_meta.get("strictly_grounded", False),
        "grounding_status": provider_meta.get("grounding_status", "deterministic"),
        "provider_used": provider_meta.get("provider_used", getattr(provider, "provider_name", "GroundedLocalProvider")),
        "fallback_reason": provider_meta.get("fallback_reason", None),
        "external_ai_connected": False,
        "authoritative_matcher": "services.match_engine",
    }
    for extra_key in ("input_tokens", "tokens_generated", "generation_time_s", "peak_vram_mb", "raw_output", "rejected_raw_output_preview", "hit_token_limit"):
        if extra_key in provider_meta:
            grounding_metadata[extra_key] = provider_meta[extra_key]

    return {
        "match_score": match_score,
        "matched_keywords": matched_kws,
        "missing_keywords": missing_kws,
        "retrieved_chunks": retrieved,
        "grounded_guidance": guidance,
        "grounding_metadata": grounding_metadata,
    }
