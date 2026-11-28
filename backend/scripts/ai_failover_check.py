"""Prove the failover: Groq 429 -> OpenRouter returns a real AI plan."""
import asyncio
import os
import sys
from unittest.mock import AsyncMock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import httpx
from openai import RateLimitError

from app.models.ai import JDAnalysis, ResumeAnalysis
from app.services.ai_service import AIService


def rate_limit(retry_after: str = "60") -> RateLimitError:
    return RateLimitError(
        "Rate limit reached",
        response=httpx.Response(
            429, headers={"retry-after": retry_after},
            request=httpx.Request("POST", "https://api.groq.com"),
        ),
        body=None,
    )


async def plan_for(ai: AIService, company: str, role: str, experience: str) -> dict:
    resume = ResumeAnalysis(skills=["python"], experience_years=2, tech_stack=["python"],
                            projects=[], education=[], keywords=["python"], gaps=[])
    jd = JDAnalysis(required_skills=["python", "sql"], preferred_skills=[],
                    experience_level=experience, role_type="backend",
                    keywords=["python"], topics=["sql", "system-design"])
    ai.groq_client.chat.completions.create = AsyncMock(side_effect=rate_limit())
    return await ai.generate_prep_plan(
        resume, jd, None, None,
        total_weeks=8,
        company_name=company,
        company_known_topics=["kafka", "distributed-systems"] if company == "Uber" else ["graphs", "bigo"],
        role_title=role,
        role_level="senior",
        role_focus_areas=["system-design", "behavioral"],
        experience_level=experience,
        jd_text="Senior backend engineer. Build distributed systems.",
        resume_text="5 years python, kubernetes, postgres.",
    )


async def main() -> None:
    ai = AIService()
    print(f"groq={bool(ai.groq_client)} openrouter={bool(ai.openrouter_client)} "
          f"models={len(ai.settings.openrouter_model_list)}")

    uber = await plan_for(ai, "Uber", "Backend Engineer", "5+")
    google = await plan_for(ai, "Google", "Machine Learning Engineer", "fresher")

    u_titles = [w["title"] for w in uber["weekly_plan"]]
    g_titles = [w["title"] for w in google["weekly_plan"]]
    print(f"\nUber/Backend/5+     -> {u_titles[:3]}")
    print(f"Google/ML/fresher   -> {g_titles[:3]}")

    # The deterministic fallback always emits literal "Week N: ..." titles.
    import re
    fallback_fmt = re.compile(r"^Week \d+:")
    bad = [n for n, t in (("Uber", u_titles), ("Google", g_titles))
           if t and fallback_fmt.match(t[0])]
    if bad:
        print(f"\nFAIL: {', '.join(bad)} fell back to the deterministic plan")
        raise SystemExit(1)
    if u_titles == g_titles:
        print("\nFAIL: both plans are identical (deterministic fallback still in use)")
        raise SystemExit(1)

    # Also confirm the plans carry the role/company grounding we asked for
    u_blob = str(uber).lower()
    print(f"\nUber plan mentions distributed/kafka: "
          f"{('kafka' in u_blob) or ('distributed' in u_blob)}")
    print(f"groq called: {ai.groq_client.chat.completions.create.call_count} time(s) (rate-limited)")
    print("\nPASS: real AI plans differ across company/role/experience")


if __name__ == "__main__":
    asyncio.run(main())
