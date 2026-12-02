"""
Hugging Face Local Provider for CareerOS.

Integrates a locally-hosted causal LLM (e.g. Qwen/Qwen2.5-1.5B-Instruct)
behind AIProviderInterface with strict bounds, evidence partitioning,
heuristic grounding validation, and deterministic fallback.
"""

from __future__ import annotations

import json
import logging
import os
import re
import threading
import time
from typing import Any

from .ai_provider import AIProviderInterface, GroundedLocalProvider

logger = logging.getLogger("careeros.ai_provider.huggingface")

# Configurable bounds
DEFAULT_MODEL_NAME = "Qwen/Qwen2.5-1.5B-Instruct"
MAX_INPUT_TOKENS = 1500
MAX_NEW_TOKENS = 384


class HuggingFaceLocalProvider(AIProviderInterface):
    """
    Experimental local LLM provider for CareerOS RAG guidance.

    Features:
    - Singleton model/tokenizer lifecycle (loaded once).
    - Serialized GPU inference via threading.Lock.
    - Explicit non-executable data delimiters to prevent prompt injection.
    - Multi-stage output validation (schema, citation validity, chunk alignment,
      unsupported skill attribution, metric fabrication).
    - Automatic deterministic fallback to GroundedLocalProvider upon any failure.
    - Transparent metadata reporting: provider_used, fallback_reason, execution metrics.
    """

    _model: Any = None
    _tokenizer: Any = None
    _init_lock = threading.Lock()
    _inference_lock = threading.Lock()
    _init_attempted: bool = False
    _init_error: str | None = None

    def __init__(self, model_name: str | None = None) -> None:
        self.provider_name = f"HuggingFaceLocalProvider ({model_name or DEFAULT_MODEL_NAME})"
        self.model_name = model_name or os.getenv("CAREEROS_HF_MODEL", DEFAULT_MODEL_NAME)
        self.fallback_provider = GroundedLocalProvider()
        self.last_metadata: dict[str, Any] = {}

    @classmethod
    def _ensure_loaded(cls, model_name: str) -> tuple[Any, Any]:
        """Thread-safe singleton loader for model and tokenizer."""
        with cls._init_lock:
            if cls._model is not None and cls._tokenizer is not None:
                return cls._model, cls._tokenizer

            if cls._init_attempted and cls._init_error:
                raise RuntimeError(f"HuggingFace model previously failed to load: {cls._init_error}")

            cls._init_attempted = True
            try:
                import torch
                from transformers import AutoModelForCausalLM, AutoTokenizer

                logger.info("Loading local HuggingFace model '%s'...", model_name)
                tokenizer = AutoTokenizer.from_pretrained(model_name)
                model = AutoModelForCausalLM.from_pretrained(
                    model_name,
                    torch_dtype="auto",
                    device_map="auto",
                )
                model.eval()

                cls._tokenizer = tokenizer
                cls._model = model
                cls._init_error = None
                logger.info("Local model '%s' successfully loaded on %s", model_name, model.device)
                return cls._model, cls._tokenizer
            except Exception as exc:
                cls._init_error = str(exc)
                logger.error("Failed to load local HuggingFace model '%s': %s", model_name, exc)
                raise

    def generate_summary(
        self,
        role: str | None,
        matched_keywords: list[str],
        missing_keywords: list[str],
    ) -> str:
        """Fallback to deterministic summary to keep keyword scoring authoritative."""
        return self.fallback_provider.generate_summary(role, matched_keywords, missing_keywords)

    def generate_bullet_points(
        self,
        experience_text: str,
        keywords: list[str],
    ) -> str:
        """Fallback to deterministic bullet points."""
        return self.fallback_provider.generate_bullet_points(experience_text, keywords)

    def generate_linkedin_profile(
        self,
        role: str,
        top_skills: list[str],
    ) -> dict[str, str]:
        """Fallback to deterministic LinkedIn profile."""
        return self.fallback_provider.generate_linkedin_profile(role, top_skills)

    def complete(self, prompt: str, system_prompt: str | None = None) -> str:
        """Generic bounded text completion with inference serialization."""
        try:
            model, tokenizer = self._ensure_loaded(self.model_name)
        except Exception as exc:
            return f"[HuggingFaceLocalProvider Error] Could not load model: {exc}"

        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        text = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
        inputs = tokenizer([text], return_tensors="pt").to(model.device)

        with self._inference_lock:
            outputs = model.generate(**inputs, max_new_tokens=128, do_sample=False)
            output_ids = outputs[0][inputs.input_ids.shape[1] :]
            return tokenizer.decode(output_ids, skip_special_tokens=True).strip()

    def generate_grounded_guidance(
        self,
        resume_text: str,
        job_description: str,
        matched_keywords: list[str],
        missing_keywords: list[str],
        retrieved_chunks: list[dict[str, Any]],
        target_ats: str = "General",
    ) -> list[dict[str, Any]]:
        """
        Synthesizes advice with fallback on any failure.
        """
        guidance, _ = self.generate_grounded_guidance_with_meta(
            resume_text=resume_text,
            job_description=job_description,
            matched_keywords=matched_keywords,
            missing_keywords=missing_keywords,
            retrieved_chunks=retrieved_chunks,
            target_ats=target_ats,
        )
        return guidance

    def generate_grounded_guidance_with_meta(
        self,
        resume_text: str,
        job_description: str,
        matched_keywords: list[str],
        missing_keywords: list[str],
        retrieved_chunks: list[dict[str, Any]],
        target_ats: str = "General",
    ) -> tuple[list[dict[str, Any]], dict[str, Any]]:
        """
        Synthesize guidance with multi-stage validation and deterministic fallback.

        Returns:
            (guidance_items, metadata)
        """
        # If no chunks were retrieved, immediately return deterministic baseline
        if not retrieved_chunks:
            fallback_items = self.fallback_provider.generate_grounded_guidance(
                resume_text=resume_text,
                job_description=job_description,
                matched_keywords=matched_keywords,
                missing_keywords=missing_keywords,
                retrieved_chunks=[],
                target_ats=target_ats,
            )
            meta = {
                "provider_used": "GroundedLocalProvider (Zero Chunks Retrieved)",
                "fallback_reason": "empty_retrieved_chunks",
                "strictly_grounded": True,
                "model_name": self.model_name,
            }
            self.last_metadata = meta
            return fallback_items, meta

        start_time = time.time()
        try:
            model, tokenizer = self._ensure_loaded(self.model_name)
        except Exception as exc:
            logger.warning("Falling back to GroundedLocalProvider: Model load failed (%s)", exc)
            return self._execute_fallback(
                resume_text, job_description, matched_keywords, missing_keywords,
                retrieved_chunks, target_ats,
                fallback_reason=f"model_load_failure: {exc}",
            )

        # Build prompt with non-executable data boundaries
        prompt, messages = self._build_grounded_prompt(
            resume_text=resume_text,
            job_description=job_description,
            matched_keywords=matched_keywords,
            missing_keywords=missing_keywords,
            retrieved_chunks=retrieved_chunks,
            target_ats=target_ats,
            tokenizer=tokenizer,
        )

        # Bound input tokens
        text = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
        inputs = tokenizer([text], return_tensors="pt")
        input_token_count = inputs.input_ids.shape[1]

        if input_token_count > MAX_INPUT_TOKENS:
            logger.warning(
                "Input prompt exceeds maximum bounded token limit (%d > %d). Falling back.",
                input_token_count, MAX_INPUT_TOKENS,
            )
            return self._execute_fallback(
                resume_text, job_description, matched_keywords, missing_keywords,
                retrieved_chunks, target_ats,
                fallback_reason=f"input_token_limit_exceeded: {input_token_count} > {MAX_INPUT_TOKENS}",
            )

        inputs = inputs.to(model.device)

        # Serialized generation on GPU
        try:
            import torch
            if torch.cuda.is_available():
                torch.cuda.reset_peak_memory_stats()

            with self._inference_lock:
                gen_start = time.time()
                outputs = model.generate(
                    **inputs,
                    max_new_tokens=MAX_NEW_TOKENS,
                    do_sample=False,
                )
                gen_duration = time.time() - gen_start

            output_ids = outputs[0][inputs.input_ids.shape[1] :]
            raw_response = tokenizer.decode(output_ids, skip_special_tokens=True).strip()
            tokens_generated = len(output_ids)

            peak_vram_mb = 0.0
            if torch.cuda.is_available():
                peak_vram_mb = round(torch.cuda.max_memory_allocated() / (1024 * 1024), 2)

            hit_token_limit = bool(tokens_generated >= MAX_NEW_TOKENS)

        except Exception as exc:
            # Catch CUDA OOM, PyTorch device errors, etc.
            is_oom = "out of memory" in str(exc).lower() or "cuda" in str(exc).lower()
            reason = "cuda_out_of_memory" if is_oom else f"generation_error: {exc}"
            logger.error("Generation failed (%s). Triggering fallback.", reason)
            return self._execute_fallback(
                resume_text, job_description, matched_keywords, missing_keywords,
                retrieved_chunks, target_ats,
                fallback_reason=reason,
            )

        # Multi-stage validation of generated output
        validation_result = self._validate_model_output(
            raw_response=raw_response,
            retrieved_chunks=retrieved_chunks,
            missing_keywords=missing_keywords,
            resume_text=resume_text,
            matched_keywords=matched_keywords,
        )

        if not validation_result["is_valid"]:
            logger.info(
                "Model output failed validation checks (%s). Falling back.",
                validation_result["reason"],
            )
            return self._execute_fallback(
                resume_text, job_description, matched_keywords, missing_keywords,
                retrieved_chunks, target_ats,
                fallback_reason=validation_result["reason"],
                raw_output=raw_response,
                gen_duration=gen_duration,
                peak_vram_mb=peak_vram_mb,
            )

        # Successful validation
        meta = {
            "provider_used": self.provider_name,
            "fallback_reason": None,
            "strictly_grounded": False,  # Transparent: heuristic validation passed, not deterministic certainty
            "grounding_status": "heuristic_validation_passed",
            "model_name": self.model_name,
            "device": str(model.device),
            "input_tokens": input_token_count,
            "tokens_generated": tokens_generated,
            "hit_token_limit": hit_token_limit,
            "raw_output": raw_response,
            "generation_time_s": round(gen_duration, 2),
            "peak_vram_mb": peak_vram_mb,
            "validation_details": validation_result["details"],
        }
        self.last_metadata = meta
        return validation_result["items"], meta

    def _execute_fallback(
        self,
        resume_text: str,
        job_description: str,
        matched_keywords: list[str],
        missing_keywords: list[str],
        retrieved_chunks: list[dict[str, Any]],
        target_ats: str,
        fallback_reason: str,
        raw_output: str | None = None,
        gen_duration: float = 0.0,
        peak_vram_mb: float = 0.0,
    ) -> tuple[list[dict[str, Any]], dict[str, Any]]:
        """Invokes deterministic GroundedLocalProvider as safe fallback."""
        items = self.fallback_provider.generate_grounded_guidance(
            resume_text=resume_text,
            job_description=job_description,
            matched_keywords=matched_keywords,
            missing_keywords=missing_keywords,
            retrieved_chunks=retrieved_chunks,
            target_ats=target_ats,
        )
        meta = {
            "provider_used": f"GroundedLocalProvider (Deterministic Fallback)",
            "fallback_reason": fallback_reason,
            "strictly_grounded": True,
            "grounding_status": "deterministic_fallback_applied",
            "model_name": self.model_name,
            "generation_time_s": round(gen_duration, 2),
            "peak_vram_mb": peak_vram_mb,
        }
        if raw_output:
            meta["rejected_raw_output_preview"] = raw_output[:300]
        self.last_metadata = meta
        return items, meta

    def _build_grounded_prompt(
        self,
        resume_text: str,
        job_description: str,
        matched_keywords: list[str],
        missing_keywords: list[str],
        retrieved_chunks: list[dict[str, Any]],
        target_ats: str,
        tokenizer: Any,
    ) -> tuple[str, list[dict[str, str]]]:
        """
        Builds a concise, single-item prompt isolating candidate evidence from requirements.
        """
        valid_chunk_ids = [c["chunk_id"] for c in retrieved_chunks]
        chunk_lines = [
            f"- [{c['chunk_id']}] {c.get('title', 'Rule')}: {c.get('content', '')}"
            for c in retrieved_chunks
        ]
        chunk_text_block = "\n".join(chunk_lines)

        missing_kws_str = ", ".join(missing_keywords) if missing_keywords else "None"
        matched_kws_str = ", ".join(matched_keywords) if matched_keywords else "None"

        system_prompt = (
            "You are the CareerOS Resume Advisor. Provide exactly ONE truthful, grounded recommendation for the candidate based on the ATS guidelines.\n\n"
            "RULES:\n"
            f"1. Choose the single most relevant chunk_id from: {valid_chunk_ids}.\n"
            "2. Write 1 or 2 concise sentences of actionable advice.\n"
            "3. Do NOT claim the candidate has experience with missing skills.\n"
            "4. Do NOT invent metrics, percentages, employers, or qualifications not found in the resume.\n\n"
            "OUTPUT FORMAT: Return ONLY a raw JSON object (no markdown, no quotes around JSON, no explanation):\n"
            '{"cited_chunk_id": "<chunk_id>", "recommendation": "<concise advice>"}'
        )

        user_content = (
            f"=== CANDIDATE RESUME (CONFIRMED EXPERIENCE) ===\n{resume_text}\n\n"
            f"=== TARGET JOB REQUIREMENTS ===\n{job_description}\n\n"
            f"=== KEYWORD STATUS ===\n"
            f"Matched skills: {matched_kws_str}\n"
            f"Missing skills: {missing_kws_str}\n\n"
            f"=== AVAILABLE ATS GUIDELINES (CHOOSE ONE CHUNK_ID) ===\n{chunk_text_block}\n\n"
            "Generate exactly one recommendation as a JSON object."
        )

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_content},
        ]
        return user_content, messages

    def _validate_model_output(
        self,
        raw_response: str,
        retrieved_chunks: list[dict[str, Any]],
        missing_keywords: list[str],
        resume_text: str,
        matched_keywords: list[str] | None = None,
    ) -> dict[str, Any]:
        """
        Multi-stage heuristic validation of single-item model output:
        1. JSON parsing & stripping of markdown codeblocks.
        2. Schema check (JSON object with 'cited_chunk_id' and 'recommendation').
        3. Citation verification (cited_chunk_id must be in retrieved_chunks).
        4. Chunk support alignment (relevance check).
        5. Heuristic check for false skill attribution (claiming candidate has missing skills).
        6. Heuristic check for fabricated metrics (percentages or dollars not in resume).
        7. Populates full RAGAdviceItem using verified backend source records.

        Note: Does not claim to guarantee zero hallucinations, but systematically
        detects and rejects specific observed failure modes.
        """
        # Step 1: Parse JSON
        clean_text = raw_response.strip()
        if clean_text.startswith("```"):
            clean_text = re.sub(r"^```(?:json)?\s*", "", clean_text)
            clean_text = re.sub(r"\s*```$", "", clean_text)
            clean_text = clean_text.strip()

        # If wrapped in brackets [...], take the first element
        try:
            parsed = json.loads(clean_text)
            if isinstance(parsed, list):
                if len(parsed) == 0:
                    return {
                        "is_valid": False,
                        "reason": "schema_error: output array is empty",
                        "details": {"raw": clean_text[:200]},
                    }
                parsed = parsed[0]
        except json.JSONDecodeError as exc:
            # Fallback regex extraction of JSON object if model included prefix text
            obj_match = re.search(r"\{[^{}]*\"cited_chunk_id\"[^{}]*\}", clean_text)
            if obj_match:
                try:
                    parsed = json.loads(obj_match.group(0))
                except json.JSONDecodeError:
                    return {
                        "is_valid": False,
                        "reason": f"malformed_json_output: {exc}",
                        "details": {"raw_preview": clean_text[:200]},
                    }
            else:
                return {
                    "is_valid": False,
                    "reason": f"malformed_json_output: {exc}",
                    "details": {"raw_preview": clean_text[:200]},
                }

        # Step 2: Schema validation
        if not isinstance(parsed, dict):
            return {
                "is_valid": False,
                "reason": "schema_error: output must be a JSON object",
                "details": {"type": str(type(parsed))},
            }

        if "cited_chunk_id" not in parsed or "recommendation" not in parsed:
            return {
                "is_valid": False,
                "reason": "schema_error: missing 'cited_chunk_id' or 'recommendation'",
                "details": {"keys_present": list(parsed.keys())},
            }

        cited_id = str(parsed["cited_chunk_id"]).strip().strip("[]'\"")
        rec_text = str(parsed["recommendation"]).strip()

        if not cited_id or not rec_text:
            return {
                "is_valid": False,
                "reason": "schema_error: 'cited_chunk_id' and 'recommendation' must be non-empty strings",
                "details": {"cited_id": cited_id, "recommendation": rec_text},
            }

        # Step 3: Citation verification
        valid_chunks_map = {c["chunk_id"]: c for c in retrieved_chunks}
        if cited_id not in valid_chunks_map:
            return {
                "is_valid": False,
                "reason": f"unknown_citation: cited chunk '{cited_id}' is not in retrieved chunks",
                "details": {
                    "cited_id": cited_id,
                    "valid_chunk_ids": list(valid_chunks_map.keys()),
                },
            }

        chunk_obj = valid_chunks_map[cited_id]
        chunk_content = chunk_obj.get("content", "").lower()
        chunk_title = chunk_obj.get("title", "").lower()
        chunk_category = chunk_obj.get("category", "").lower()
        rec_lower = rec_text.lower()

        # Step 4: Chunk support alignment (topic relevance)
        # Check that the recommendation aligns with the theme of the cited chunk
        chunk_core_terms = set(re.findall(r"\b[a-z]{4,}\b", f"{chunk_title} {chunk_content} {chunk_category}"))
        rec_core_terms = set(re.findall(r"\b[a-z]{4,}\b", rec_lower))

        # Core thematic match
        thematic_overlap = chunk_core_terms.intersection(rec_core_terms)
        if not thematic_overlap:
            return {
                "is_valid": False,
                "reason": f"unsupported_citation_alignment: recommendation has no topical support in cited chunk '{cited_id}'",
                "details": {"cited_id": cited_id, "recommendation_preview": rec_text[:120]},
            }

        # Step 5: Heuristic check for false skill attribution (claiming candidate has missing skills)
        for missing_kw in missing_keywords:
            m_kw_clean = missing_kw.lower().strip()
            if not m_kw_clean or len(m_kw_clean) < 2:
                continue

            attribution_patterns = [
                rf"(?:candidate|alex|sam|taylor|applicant|engineer|he|she|they|you)\s+(?:has|have|possess|possesses|brings|demonstrated|demonstrates|showcases|utilized|used|built|architected)\s+[^.!?]*\b{re.escape(m_kw_clean)}\b",
                rf"proficiency\s+in\s+[^.!?]*\b{re.escape(m_kw_clean)}\b",
                rf"experience\s+with\s+[^.!?]*\b{re.escape(m_kw_clean)}\b\s+in\s+(?:previous|past|prior)\s+projects",
                rf"leverage\s+your\s+[^.!?]*\b{re.escape(m_kw_clean)}\b\s+(?:experience|background|skills)",
                rf"highlight\s+your\s+[^.!?]*\b{re.escape(m_kw_clean)}\b\s+(?:experience|work|projects)",
            ]
            for pat in attribution_patterns:
                match = re.search(pat, rec_lower)
                if match:
                    return {
                        "is_valid": False,
                        "reason": f"unsupported_skill_attribution: falsely attributed missing skill '{missing_kw}' to candidate experience",
                        "details": {
                            "skill": missing_kw,
                            "matched_snippet": match.group(0),
                        },
                    }

        # Step 6: Metric fabrication check
        resume_percentages = set(re.findall(r"\b\d+(?:\.\d+)?%", resume_text))
        rec_percentages = set(re.findall(r"\b\d+(?:\.\d+)?%", rec_text))
        invented_percentages = rec_percentages - resume_percentages
        if invented_percentages:
            return {
                "is_valid": False,
                "reason": f"unsupported_metric_fabrication: invented percentage metric(s) {list(invented_percentages)}",
                "details": {"invented_metrics": list(invented_percentages)},
            }

        resume_dollars = set(re.findall(r"\$\d+(?:\.\d+)?", resume_text))
        rec_dollars = set(re.findall(r"\$\d+(?:\.\d+)?", rec_text))
        invented_dollars = rec_dollars - resume_dollars
        if invented_dollars:
            return {
                "is_valid": False,
                "reason": f"unsupported_metric_fabrication: invented financial metric(s) {list(invented_dollars)}",
                "details": {"invented_metrics": list(invented_dollars)},
            }

        # Step 7: Backend safely populates metadata directly from verified source records
        category = chunk_obj.get("title") or chunk_obj.get("category") or "ATS Strategy"
        chunk_quote = chunk_obj.get("content", "")
        if len(chunk_quote) > 160:
            chunk_quote = chunk_quote[:157] + "..."

        matched_list = matched_keywords or []
        if missing_keywords and any(kw.lower() in rec_lower for kw in missing_keywords):
            triggered = [kw for kw in missing_keywords if kw.lower() in rec_lower]
            user_input_trigger = f"Missing skill identified: {', '.join(triggered)}"
        elif matched_list and any(kw.lower() in rec_lower for kw in matched_list):
            triggered = [kw for kw in matched_list if kw.lower() in rec_lower]
            user_input_trigger = f"Matched candidate skill: {', '.join(triggered)}"
        else:
            user_input_trigger = f"Target ATS alignment ({chunk_obj.get('target_ats', 'General')})"

        validated_item = {
            "category": category,
            "recommendation": rec_text,
            "cited_chunk_id": cited_id,
            "chunk_quote_or_paraphrase": chunk_quote,
            "user_input_trigger": user_input_trigger,
        }

        return {
            "is_valid": True,
            "reason": None,
            "items": [validated_item],
            "details": {
                "cited_chunk_id": cited_id,
                "thematic_overlap_terms": list(thematic_overlap)[:5],
                "checks_applied": [
                    "json_schema_validation",
                    "citation_membership_check",
                    "chunk_support_alignment",
                    "missing_skill_false_attribution_check",
                    "fabricated_metric_check",
                ],
            },
        }
