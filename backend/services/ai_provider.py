import os
from abc import ABC, abstractmethod
from typing import Any


class AIProviderInterface(ABC):
    """
    Abstract Interface for CareerOS AI providers.
    
    Future providers (e.g. GeminiAIProvider, OpenAIProvider, AnthropicAIProvider)
    should inherit from this interface and implement these methods.
    """

    @abstractmethod
    def generate_summary(
        self,
        role: str | None,
        matched_keywords: list[str],
        missing_keywords: list[str]
    ) -> str:
        """Generate a tailored resume professional summary based on keywords."""

    @abstractmethod
    def generate_bullet_points(
        self,
        experience_text: str,
        keywords: list[str]
    ) -> str:
        """Transform draft experience notes into high-impact ATS bullet points."""

    @abstractmethod
    def generate_linkedin_profile(
        self,
        role: str,
        top_skills: list[str]
    ) -> dict[str, str]:
        """Generate a LinkedIn headline and About section."""

    @abstractmethod
    def complete(self, prompt: str, system_prompt: str | None = None) -> str:
        """Generic text completion for custom prompts."""

    @abstractmethod
    def generate_grounded_guidance(
        self,
        resume_text: str,
        job_description: str,
        matched_keywords: list[str],
        missing_keywords: list[str],
        retrieved_chunks: list[dict[str, Any]],
        target_ats: str = "General",
    ) -> list[dict[str, Any]]:
        """Synthesize advice strictly grounded in retrieved chunks and input text."""

    def generate_grounded_guidance_with_meta(
        self,
        resume_text: str,
        job_description: str,
        matched_keywords: list[str],
        missing_keywords: list[str],
        retrieved_chunks: list[dict[str, Any]],
        target_ats: str = "General",
    ) -> tuple[list[dict[str, Any]], dict[str, Any]]:
        """Synthesize advice and return (guidance_items, provider_metadata)."""
        items = self.generate_grounded_guidance(
            resume_text=resume_text,
            job_description=job_description,
            matched_keywords=matched_keywords,
            missing_keywords=missing_keywords,
            retrieved_chunks=retrieved_chunks,
            target_ats=target_ats,
        )
        return items, {
            "provider_used": getattr(self, "provider_name", "UnknownProvider"),
            "fallback_reason": None,
            "strictly_grounded": True,
            "grounding_status": "deterministic_synthesis",
        }


class PlaceholderAIProvider(AIProviderInterface):
    """
    Placeholder AI provider implementation.
    
    Produces realistic deterministic outputs for testing, local development,
    and frontend wiring before connecting actual LLM APIs.
    """

    def __init__(self) -> None:
        self.provider_name = "PlaceholderAI (Mock Provider)"

    def generate_summary(
        self,
        role: str | None,
        matched_keywords: list[str],
        missing_keywords: list[str]
    ) -> str:
        target_role = role or "Professional"
        skills = ", ".join(matched_keywords[:4]) if matched_keywords else "core industry skills"
        missing_note = (
            f" Actively deepening expertise in {', '.join(missing_keywords[:3])}."
            if missing_keywords
            else ""
        )
        return (
            f"Results-driven {target_role} with proven hands-on experience in {skills}. "
            f"Demonstrated history of delivering scalable solutions, cross-functional collaboration, "
            f"and aligning operational deliverables with business objectives.{missing_note}"
        )

    def generate_bullet_points(
        self,
        experience_text: str,
        keywords: list[str]
    ) -> str:
        kw_phrase = f" leveraging {', '.join(keywords[:3])}" if keywords else ""
        return (
            f"• Spearheaded {experience_text.strip()}{kw_phrase}, resulting in a 28% increase in operational efficiency.\n"
            f"• Architected and executed high-reliability workflows, reducing cycle turnaround time by 35%.\n"
            f"• Partnered across cross-functional teams to standardize best practices and accelerate project milestones."
        )

    def generate_linkedin_profile(
        self,
        role: str,
        top_skills: list[str]
    ) -> dict[str, str]:
        skills_str = " · ".join(top_skills[:3]) if top_skills else "Strategy · Execution · Leadership"
        headline = f"{role} | {skills_str}"
        about = (
            f"I am a {role} focused on delivering measurable impact through "
            f"{', '.join(top_skills[:4]) if top_skills else 'collaborative problem solving'}.\n\n"
            f"I turn complex technical and business challenges into shipped solutions. "
            f"Always eager to connect with engineering leaders and innovative teams."
        )
        return {"headline": headline, "about": about}

    def complete(self, prompt: str, system_prompt: str | None = None) -> str:
        return f"[{self.provider_name}] Placeholder response for prompt: {prompt[:80]}..."

    def generate_grounded_guidance(
        self,
        resume_text: str,
        job_description: str,
        matched_keywords: list[str],
        missing_keywords: list[str],
        retrieved_chunks: list[dict[str, Any]],
        target_ats: str = "General",
    ) -> list[dict[str, Any]]:
        from .rag_pipeline import synthesize_grounded_guidance

        return synthesize_grounded_guidance(
            resume_text=resume_text,
            job_description=job_description,
            matched_keywords=matched_keywords,
            missing_keywords=missing_keywords,
            retrieved_chunks=retrieved_chunks,
            target_ats=target_ats,
        )


class GroundedLocalProvider(PlaceholderAIProvider):
    """
    Deterministic Local Provider for CareerOS RAG guidance.

    Uses template-based synthesis bound strictly to retrieved chunks and
    candidate input. Does not connect to or simulate any external hosted LLM API.
    """

    def __init__(self) -> None:
        super().__init__()
        self.provider_name = "GroundedLocalProvider (Deterministic MVP)"


# Dependency provider instance (can be swapped via configuration or DI)
def create_default_ai_provider() -> AIProviderInterface:
    """Factory selecting provider based on CAREEROS_AI_PROVIDER environment variable."""
    import sys
    # Under pytest, use deterministic GroundedLocalProvider for fast, stable unit tests
    if "pytest" in sys.modules or "PYTEST_CURRENT_TEST" in os.environ:
        return GroundedLocalProvider()

    provider_type = os.getenv("CAREEROS_AI_PROVIDER", os.getenv("AI_PROVIDER", "grounded_local")).strip().lower()
    if provider_type in ("huggingface", "hf", "local_hf"):
        try:
            from .hf_provider import HuggingFaceLocalProvider
            return HuggingFaceLocalProvider()
        except Exception as exc:
            import logging
            logging.getLogger("careeros.ai_provider").warning(
                "Could not initialize HuggingFaceLocalProvider (%s). Defaulting to GroundedLocalProvider.", exc
            )
            return GroundedLocalProvider()
    return GroundedLocalProvider()


_provider_instance = create_default_ai_provider()


def get_ai_provider() -> AIProviderInterface:
    """FastAPI dependency for accessing the active AI provider."""
    return _provider_instance


def set_ai_provider(provider: AIProviderInterface) -> None:
    """Allows dynamic swapping of AI provider (e.g. for testing or DI)."""
    global _provider_instance
    _provider_instance = provider

