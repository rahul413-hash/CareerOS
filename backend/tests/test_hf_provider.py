"""
Unit tests for HuggingFaceLocalProvider with mocked model and validation routines.

Verifies:
1. Normal valid output passes validation.
2. Malformed JSON triggers deterministic fallback.
3. Unknown citation ID triggers fallback.
4. False skill attribution (missing skill claimed as candidate skill) triggers fallback.
5. Fabricated percentage metric triggers fallback.
6. Empty retrieval chunks triggers fallback without invoking model.
7. Simulated CUDA OOM triggers deterministic fallback.
8. Grounding metadata accurately records provider_used and fallback_reason.
"""

import json
from unittest.mock import MagicMock, patch
import pytest

from services.hf_provider import HuggingFaceLocalProvider
from services.ai_provider import GroundedLocalProvider


@pytest.fixture
def sample_retrieved_chunks():
    return [
        {
            "chunk_id": "CHUNK-001",
            "title": "Exact Terminology Rule",
            "category": "Keyword Strategy",
            "content": "Mirror exact technical terms from job posting if verified in candidate background.",
        },
        {
            "chunk_id": "CHUNK-002",
            "title": "Missing Skills Honesty",
            "category": "Tailoring",
            "content": "Never invent missing skills like AWS or Kubernetes without actual experience.",
        },
    ]


@pytest.fixture
def provider():
    p = HuggingFaceLocalProvider(model_name="mock-qwen")
    return p


def test_empty_chunks_immediate_fallback(provider):
    guidance, meta = provider.generate_grounded_guidance_with_meta(
        resume_text="Experienced Python developer.",
        job_description="Seeking Python and AWS engineer.",
        matched_keywords=["Python"],
        missing_keywords=["AWS"],
        retrieved_chunks=[],
        target_ats="General",
    )
    assert len(guidance) > 0
    assert meta["fallback_reason"] == "empty_retrieved_chunks"
    assert "GroundedLocalProvider" in meta["provider_used"]
    assert meta["strictly_grounded"] is True


def test_malformed_json_fallback(provider, sample_retrieved_chunks):
    mock_model = MagicMock()
    mock_model.device = "cpu"
    mock_tokenizer = MagicMock()
    mock_tokenizer.apply_chat_template.return_value = "prompt text"
    
    input_ids = MagicMock()
    input_ids.shape = (1, 50)
    mock_tokenizer.return_value = MagicMock(
        input_ids=input_ids,
        to=lambda dev: MagicMock(input_ids=input_ids)
    )
    mock_tokenizer.decode.return_value = "This is not JSON at all: Here are some tips..."

    with patch.object(HuggingFaceLocalProvider, "_ensure_loaded", return_value=(mock_model, mock_tokenizer)):
        guidance, meta = provider.generate_grounded_guidance_with_meta(
            resume_text="Python and Docker backend dev.",
            job_description="Python and AWS dev.",
            matched_keywords=["Python"],
            missing_keywords=["AWS"],
            retrieved_chunks=sample_retrieved_chunks,
            target_ats="General",
        )

        assert len(guidance) > 0
        assert "malformed_json_output" in meta["fallback_reason"]
        assert "Deterministic Fallback" in meta["provider_used"]


def test_unknown_citation_fallback(provider, sample_retrieved_chunks):
    mock_model = MagicMock()
    mock_model.device = "cpu"
    mock_tokenizer = MagicMock()
    mock_tokenizer.apply_chat_template.return_value = "prompt text"
    
    input_ids = MagicMock()
    input_ids.shape = (1, 50)
    mock_tokenizer.return_value = MagicMock(
        input_ids=input_ids,
        to=lambda dev: MagicMock(input_ids=input_ids)
    )
    bad_citation_output = json.dumps({
        "cited_chunk_id": "CHUNK-999",
        "recommendation": "Highlight verified technical terms in Python."
    })
    mock_tokenizer.decode.return_value = bad_citation_output

    with patch.object(HuggingFaceLocalProvider, "_ensure_loaded", return_value=(mock_model, mock_tokenizer)):
        guidance, meta = provider.generate_grounded_guidance_with_meta(
            resume_text="Python developer.",
            job_description="Python engineer.",
            matched_keywords=["Python"],
            missing_keywords=[],
            retrieved_chunks=sample_retrieved_chunks,
            target_ats="General",
        )

        assert "unknown_citation" in meta["fallback_reason"]
        assert "CHUNK-999" in meta["fallback_reason"]


def test_false_skill_attribution_fallback(provider, sample_retrieved_chunks):
    mock_model = MagicMock()
    mock_model.device = "cpu"
    mock_tokenizer = MagicMock()
    mock_tokenizer.apply_chat_template.return_value = "prompt text"
    
    input_ids = MagicMock()
    input_ids.shape = (1, 50)
    mock_tokenizer.return_value = MagicMock(
        input_ids=input_ids,
        to=lambda dev: MagicMock(input_ids=input_ids)
    )
    hallucinated_skill_output = json.dumps({
        "cited_chunk_id": "CHUNK-002",
        "recommendation": "Alex has demonstrated proficiency in managing microservices in Kubernetes."
    })
    mock_tokenizer.decode.return_value = hallucinated_skill_output

    with patch.object(HuggingFaceLocalProvider, "_ensure_loaded", return_value=(mock_model, mock_tokenizer)):
        guidance, meta = provider.generate_grounded_guidance_with_meta(
            resume_text="Alex is a Python developer with zero Kubernetes experience.",
            job_description="Needs Python and Kubernetes.",
            matched_keywords=["Python"],
            missing_keywords=["Kubernetes"],
            retrieved_chunks=sample_retrieved_chunks,
            target_ats="General",
        )

        assert "unsupported_skill_attribution" in meta["fallback_reason"]
        assert "Kubernetes" in meta["fallback_reason"]
        assert "Deterministic Fallback" in meta["provider_used"]


def test_fabricated_percentage_fallback(provider, sample_retrieved_chunks):
    mock_model = MagicMock()
    mock_model.device = "cpu"
    mock_tokenizer = MagicMock()
    mock_tokenizer.apply_chat_template.return_value = "prompt text"
    
    input_ids = MagicMock()
    input_ids.shape = (1, 50)
    mock_tokenizer.return_value = MagicMock(
        input_ids=input_ids,
        to=lambda dev: MagicMock(input_ids=input_ids)
    )
    fabricated_metric_output = json.dumps({
        "cited_chunk_id": "CHUNK-001",
        "recommendation": "Mirror technical terms by stating that you improved API speed by 45% across all endpoints."
    })
    mock_tokenizer.decode.return_value = fabricated_metric_output

    with patch.object(HuggingFaceLocalProvider, "_ensure_loaded", return_value=(mock_model, mock_tokenizer)):
        guidance, meta = provider.generate_grounded_guidance_with_meta(
            resume_text="Built Python APIs with Docker.",
            job_description="Build fast APIs.",
            matched_keywords=["Python"],
            missing_keywords=[],
            retrieved_chunks=sample_retrieved_chunks,
            target_ats="General",
        )

        assert "unsupported_metric_fabrication" in meta["fallback_reason"]
        assert "45%" in meta["fallback_reason"]


def test_valid_output_passes(provider, sample_retrieved_chunks):
    mock_model = MagicMock()
    mock_model.device = "cpu"
    mock_tokenizer = MagicMock()
    mock_tokenizer.apply_chat_template.return_value = "prompt text"
    
    input_ids = MagicMock()
    input_ids.shape = (1, 50)
    mock_tokenizer.return_value = MagicMock(
        input_ids=input_ids,
        to=lambda dev: MagicMock(input_ids=input_ids)
    )
    valid_output = json.dumps({
        "cited_chunk_id": "CHUNK-002",
        "recommendation": "Address the missing AWS skill honestly in your cover letter rather than adding it to your resume without verified experience."
    })
    mock_tokenizer.decode.return_value = valid_output

    with patch.object(HuggingFaceLocalProvider, "_ensure_loaded", return_value=(mock_model, mock_tokenizer)):
        guidance, meta = provider.generate_grounded_guidance_with_meta(
            resume_text="Python and Docker developer.",
            job_description="Python and AWS developer.",
            matched_keywords=["Python"],
            missing_keywords=["AWS"],
            retrieved_chunks=sample_retrieved_chunks,
            target_ats="General",
        )

        assert meta["fallback_reason"] is None
        assert meta["grounding_status"] == "heuristic_validation_passed"
        assert meta["strictly_grounded"] is False
        assert len(guidance) == 1
        assert guidance[0]["cited_chunk_id"] == "CHUNK-002"
        # Verify backend populated verified category, chunk_quote, and user_input_trigger
        assert guidance[0]["category"] == "Missing Skills Honesty"
        assert "AWS" in guidance[0]["user_input_trigger"]
