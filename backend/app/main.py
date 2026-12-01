from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.core.config import get_settings
from app.api.routes import admin, auth, companies, questions, prep, practice, exams, progress


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    print("Starting PlacePrep API...")
    yield
    # Shutdown
    print("Shutting down PlacePrep API...")


settings = get_settings()

app = FastAPI(
    title="PlacePrep API",
    description="Placement Preparation Platform API",
    version="1.0.0",
    lifespan=lifespan
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers with /api prefix
api_prefix = "/api"
app.include_router(auth.router, prefix=api_prefix)
app.include_router(companies.router, prefix=api_prefix)
app.include_router(questions.router, prefix=api_prefix)
app.include_router(prep.router, prefix=api_prefix)
app.include_router(practice.router, prefix=api_prefix)
app.include_router(exams.router, prefix=api_prefix)
app.include_router(progress.router, prefix=api_prefix)
app.include_router(admin.router, prefix=api_prefix)


@app.get("/")
async def root():
    return {"message": "PlacePrep API", "version": "1.0.0"}


@app.get("/health")
async def health_check():
    """Liveness check plus an AI provider snapshot.

    Render polls this path, so it also answers "why did generation fall back?"
    without needing server logs: any provider with ready=false is cooling down
    after a quota/error response.
    """
    from app.services.ai_service import get_ai_service

    ai = get_ai_service()
    providers = ai.provider_status()
    return {
        "status": "healthy",
        "ai": {
            "any_ready": any(p["ready"] for p in providers),
            "providers": providers,
            "last_error": ai.last_error,
            # Not secrets: lets a deployment be audited from outside, so
            # "response cut off at max_tokens" can be confirmed without logs.
            "config": {
                "max_output_tokens": ai.settings.GROQ_MAX_OUTPUT_TOKENS,
                "groq_model": ai.settings.GROQ_MODEL,
                "gemini_model": ai.settings.GEMINI_MODEL,
                "openrouter_models": ai.settings.openrouter_model_list,
            },
        },
    }
