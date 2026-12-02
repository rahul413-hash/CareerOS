from .analyze import router as analyze_router
from .auth import router as auth_router
from .feedback import router as feedback_router
from .health import router as health_router
from .rag_advisor import router as rag_advisor_router
from .tracker import router as tracker_router
from .uploads import router as uploads_router

__all__ = [
    "analyze_router",
    "auth_router",
    "feedback_router",
    "health_router",
    "rag_advisor_router",
    "tracker_router",
    "uploads_router",
]
