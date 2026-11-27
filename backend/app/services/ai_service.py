"""AI service with deterministic fallbacks.

The application must remain usable without API keys, so every method that is
called on a critical path (resume/JD analysis, prep plan, feedback) has a
rule-based fallback.
"""
import json
import logging
import re
from time import monotonic
from typing import Any, Dict, List, Optional
from uuid import UUID

from anthropic import AsyncAnthropic
from openai import AsyncOpenAI, NotFoundError, RateLimitError

from app.core.config import get_settings
from app.models.ai import (
    CodeFeedbackRequest,
    CodeFeedbackResponse,
    JDAnalysis,
    QuestionGenerationRequest,
    ResumeAnalysis,
)

logger = logging.getLogger(__name__)

KNOWN_TOPICS = [
    "arrays",
    "strings",
    "linked-lists",
    "trees",
    "graphs",
    "hash-tables",
    "sorting",
    "dynamic-programming",
    "recursion",
    "system-design",
    "behavioral",
    "sql",
    "oop",
    "concurrency",
    "api-design",
]

PLACEHOLDER_KEYS = {
    "",
    "your-openai-api-key",
    "your-anthropic-api-key",
    "your-opencode-api-key",
    "your-groq-api-key",
    "your-gemini-api-key",
    "changeme",
}


def _usable_key(value: Optional[str]) -> bool:
    return bool(value) and value.strip().lower() not in PLACEHOLDER_KEYS


def _retry_seconds(exc: RateLimitError) -> float:
    """Groq and Gemini sometimes put the reset duration only in the body."""
    try:
        return max(1, float(exc.response.headers['retry-after']))
    except (KeyError, ValueError):
        message = f'{exc} {exc.body}'
        match = re.search(r'(?:try again|retry) in\s+((?:\d+(?:\.\d+)?[hms])+)', message, re.I)
        if match:
            units = {'h': 3600, 'm': 60, 's': 1}
            return max(1, sum(float(n) * units[u] for n, u in re.findall(r'(\d+(?:\.\d+)?)([hms])', match[1])))
        return 60


def _extract_json(text: str) -> Any:
    """Parse JSON from a model response, tolerating markdown fences."""
    text = text.strip()
    fenced = re.search(r"```(?:json)?\s*(.*?)```", text, re.DOTALL)
    if fenced:
        text = fenced.group(1).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    start_candidates = [i for i in (text.find("{"), text.find("[")) if i != -1]
    if not start_candidates:
        raise ValueError("Model response did not contain JSON")
    start = min(start_candidates)
    end = max(text.rfind("}"), text.rfind("]"))
    if end <= start:
        raise ValueError("Model response did not contain valid JSON")
    return json.loads(text[start : end + 1])


class AIService:
    def __init__(self):
        self.settings = get_settings()
        self.groq_client = None
        self.groq_retry_at = 0.0
        self.gemini_client = None
        self.gemini_retry_at = 0.0
        self.opencode_client = None
        self.openai_client = None
        self.anthropic_client = None

        if _usable_key(self.settings.GROQ_API_KEY):
            self.groq_client = AsyncOpenAI(
                api_key=self.settings.GROQ_API_KEY,
                base_url=self.settings.GROQ_BASE_URL,
                max_retries=0,
            )

        if _usable_key(self.settings.GEMINI_API_KEY):
            self.gemini_client = AsyncOpenAI(
                api_key=self.settings.GEMINI_API_KEY,
                base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
                max_retries=0,
            )
        if _usable_key(self.settings.OPENCODE_API_KEY):
            self.opencode_client = AsyncOpenAI(
                api_key=self.settings.OPENCODE_API_KEY, base_url=self.settings.OPENCODE_BASE_URL,
            )

        if _usable_key(self.settings.OPENAI_API_KEY):
            self.openai_client = AsyncOpenAI(api_key=self.settings.OPENAI_API_KEY)
        if _usable_key(self.settings.ANTHROPIC_API_KEY):
            self.anthropic_client = AsyncAnthropic(api_key=self.settings.ANTHROPIC_API_KEY)

    @property
    def available(self) -> bool:
        return bool(
            (self.groq_client and monotonic() >= self.groq_retry_at)
            or (self.gemini_client and monotonic() >= self.gemini_retry_at)
            or self.opencode_client
            or self.openai_client
            or self.anthropic_client
        )

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    async def analyze_resume(self, resume_text: str) -> ResumeAnalysis:
        prompt = f"""Analyze this resume and extract structured information. Return JSON only.

Resume:
{resume_text}

Return JSON with:
- skills: array of technical skills
- experience_years: number (or null)
- tech_stack: array of technologies/frameworks
- projects: array of {{name, description, technologies}}
- education: array of {{degree, institution, year}}
- keywords: array of important keywords
- gaps: array of potential skill gaps for software engineering roles"""

        try:
            return ResumeAnalysis(**_extract_json(await self._call_llm(prompt, 0.3, groq_budget=256)))
        except Exception as exc:
            logger.info("Resume analysis fallback: %s", exc)
            return self._fallback_resume(resume_text)

    async def analyze_jd(self, jd_text: str) -> JDAnalysis:
        prompt = f"""Analyze this job description and extract structured information. Return JSON only.

Job Description:
{jd_text}

Return JSON with:
- required_skills: array of required technical skills
- preferred_skills: array of preferred/nice-to-have skills
- experience_level: "fresher" | "1-3" | "3-5" | "5+"
- role_type: "software-engineer" | "ml-engineer" | "data-engineer" | "devops" | "frontend" | "backend" | "fullstack" | "other"
- keywords: array of important keywords
- topics: array of interview topics likely to be covered (e.g., "arrays", "system-design", "sql")"""

        try:
            return JDAnalysis(**_extract_json(await self._call_llm(prompt, 0.3, groq_budget=256)))
        except Exception as exc:
            logger.info("JD analysis fallback: %s", exc)
            return self._fallback_jd(jd_text)

    async def generate_questions(
        self, request: QuestionGenerationRequest
    ) -> List[Dict[str, Any]]:
        context = json.dumps(request.context) if request.context else "{}"
        prompt = f"""Generate {request.count} interview question(s) for:
- Company: {request.company_id or 'Any'}
- Role: {request.role_id or 'Any'}
- Topic: {request.topic}
- Subtopic: {request.subtopic or 'Any'}
- Difficulty: {request.difficulty}
- Type: {request.type}
- Context: {context}

Return a JSON array of questions with title, description, constraints, examples
(input/output/explanation), starter_code for python/javascript/java/cpp, solution,
explanation, time_limit_minutes and tags."""

        data = _extract_json(await self._call_llm(prompt, 0.7))
        return data if isinstance(data, list) else [data]

    async def generate_code_feedback(self, request: CodeFeedbackRequest) -> CodeFeedbackResponse:
        prompt = f"""Analyze this code submission and provide feedback. Return JSON only.

Language: {request.language}
Passed: {request.passed}
Test Results: {json.dumps(request.test_results)}

User Code:
```
{request.user_code}
```

Return JSON with correctness, time_complexity, space_complexity, suggestions,
alternative_approach and edge_cases_missed."""

        try:
            payload = _extract_json(await self._call_llm(prompt, 0.3))
            return CodeFeedbackResponse(**payload)
        except Exception as exc:
            logger.info("Code feedback fallback: %s", exc)
            return self._fallback_code_feedback(request)

    async def generate_prep_plan(
        self,
        resume_analysis: ResumeAnalysis,
        jd_analysis: JDAnalysis,
        company_id: Optional[UUID],
        role_id: Optional[UUID],
        total_weeks: int = 8,
        company_name: Optional[str] = None,
        company_known_topics: Optional[List[str]] = None,
        role_title: Optional[str] = None,
        role_level: Optional[str] = None,
        role_focus_areas: Optional[List[str]] = None,
        experience_level: Optional[str] = None,
        jd_text: Optional[str] = None,
        resume_text: Optional[str] = None,
    ) -> Dict[str, Any]:
        candidate_level = experience_level or jd_analysis.experience_level
        known = ", ".join(company_known_topics or []) or "n/a"
        focus = ", ".join(role_focus_areas or []) or "n/a"
        jd_excerpt = (jd_text or "").strip()[:2500] or "(none provided)"
        resume_excerpt = (resume_text or "").strip()[:2000] or "(none provided)"

        prompt = f"""Create a {total_weeks}-week interview preparation plan. Return JSON only.

Target company: {company_name or company_id}
Company known interview topics: {known}
Target role: {role_title or role_id}
Role level (intern/junior/mid/senior/...): {role_level or "unknown"}
Role focus areas: {focus}
Candidate experience level: {candidate_level}
Resume/skill level (candidate is at): {resume_analysis.model_dump_json()}
Job description analysis: {jd_analysis.model_dump_json()}

Job description (source of truth for topics when present):
{jd_excerpt}

Resume excerpt (candidate current level):
{resume_excerpt}

Rules:
- Prioritize topics from the job description and role focus areas
- Scale depth by experience level (fresher → fundamentals first; senior → system-design/behavioral heavy)
- Address gaps between the resume and JD requirements
- Weight company known topics higher when they appear in the JD or resume gaps
- Weekly load should fit a part-time prep schedule (~6-12 hours/week)

Return JSON with focus_areas (topic -> priority 1-10) and weekly_plan, an array of
{total_weeks} objects containing week_number, title, description, topics,
learning_objectives, estimated_hours and question_counts (topic -> count)."""

        try:
            plan = _extract_json(await self._call_llm(prompt, 0.5))
            if isinstance(plan, dict) and plan.get("weekly_plan"):
                return plan
        except Exception as exc:
            logger.info("Prep plan fallback: %s", exc)

        return self._fallback_prep_plan(
            resume_analysis,
            jd_analysis,
            total_weeks,
            experience_level=candidate_level,
            company_topics=company_known_topics,
            role_topics=role_focus_areas,
            role_title=role_title,
        )

    async def generate_exam_feedback(self, exam_data: Dict[str, Any]) -> Dict[str, Any]:
        prompt = f"""Analyze this mock exam performance and provide feedback. Return JSON only.

Exam Data: {json.dumps(exam_data)}

Return JSON with feedback, strengths, weaknesses, recommendations and topic_priority."""

        try:
            payload = _extract_json(await self._call_llm(prompt, 0.4))
            if isinstance(payload, dict):
                return payload
        except Exception as exc:
            logger.info("Exam feedback fallback: %s", exc)

        return self._fallback_exam_feedback(exam_data)

    # ------------------------------------------------------------------
    # LLM plumbing
    # ------------------------------------------------------------------
    async def _call_llm(self, prompt: str, temperature: float = 0.5, *, groq_budget: Optional[int] = None) -> str:
        if not self.available:
            raise RuntimeError("No AI provider currently available")

        errors: List[str] = []

        # 1. Groq (Primary)
        if self.groq_client and monotonic() >= self.groq_retry_at:
            try:
                response = await self.groq_client.chat.completions.create(
                    model=self.settings.GROQ_MODEL,
                    temperature=temperature,
                    max_tokens=min(groq_budget or self.settings.GROQ_MAX_OUTPUT_TOKENS, self.settings.GROQ_MAX_OUTPUT_TOKENS),
                    messages=[{"role": "user", "content": prompt}],
                )
                content = response.choices[0].message.content or ""
                if content:
                    return content
                raise RuntimeError("Groq returned empty content")
            except Exception as exc:
                if isinstance(exc, RateLimitError):
                    delay = _retry_seconds(exc)
                    self.groq_retry_at = monotonic() + delay
                    logger.warning("Groq quota reached; pausing requests for %.1fs", delay)
                    errors.append("Groq quota reached")
                else:
                    errors.append(f"Groq: {exc}")
                    logger.warning("Groq request failed: %s", exc)

        # 2. Gemini (Secondary / Fallback)
        if self.gemini_client and monotonic() >= self.gemini_retry_at:
            try:
                response = await self.gemini_client.chat.completions.create(
                    model=self.settings.GEMINI_MODEL, temperature=temperature,
                    messages=[{"role": "user", "content": prompt}],
                )
                content = response.choices[0].message.content
                if content:
                    return content
                raise RuntimeError("Gemini returned empty content")
            except Exception as exc:
                if isinstance(exc, NotFoundError):
                    self.gemini_retry_at = monotonic() + 300
                    logger.warning("Gemini model %s returned 404; check GEMINI_MODEL in backend/.env. Pausing for 5 minutes.", self.settings.GEMINI_MODEL)
                    errors.append("Gemini model not found")
                elif isinstance(exc, RateLimitError):
                    delay = _retry_seconds(exc)
                    self.gemini_retry_at = monotonic() + delay
                    logger.warning("Gemini quota reached; pausing requests for %.1fs", delay)
                    errors.append("Gemini quota reached")
                else:
                    errors.append(f"Gemini: {exc}")
                    logger.warning("Gemini request failed: %s", exc)


        if self.opencode_client:
            try:
                response = await self.opencode_client.chat.completions.create(
                    model=self.settings.OPENCODE_MODEL,
                    temperature=temperature,
                    max_tokens=8000,
                    messages=[{"role": "user", "content": prompt}],
                )
                content = response.choices[0].message.content or ""
                if content:
                    return content
                raise RuntimeError("OpenCode returned empty content")
            except Exception as exc:
                errors.append(f"OpenCode: {exc}")
                logger.warning("OpenCode request failed: %s", exc)

        if self.anthropic_client:
            try:
                response = await self.anthropic_client.messages.create(
                    model="claude-3-5-sonnet-20241022",
                    max_tokens=8000,
                    temperature=temperature,
                    messages=[{"role": "user", "content": prompt}],
                )
                return response.content[0].text
            except Exception as exc:
                errors.append(f"Anthropic: {exc}")
                logger.warning("Anthropic request failed: %s", exc)

        if self.openai_client:
            try:
                response = await self.openai_client.chat.completions.create(
                    model="gpt-4o",
                    temperature=temperature,
                    max_tokens=8000,
                    messages=[{"role": "user", "content": prompt}],
                )
                content = response.choices[0].message.content or ""
                if content:
                    return content
                raise RuntimeError("OpenAI returned empty content")
            except Exception as exc:
                errors.append(f"OpenAI: {exc}")
                logger.warning("OpenAI request failed: %s", exc)

        raise RuntimeError(
            "No AI provider available"
            + (f" ({'; '.join(errors)})" if errors else "")
        )

    # ------------------------------------------------------------------
    # Deterministic fallbacks
    # ------------------------------------------------------------------
    @staticmethod
    def _keywords(text: str, candidates: List[str]) -> List[str]:
        lowered = text.lower()
        return [item for item in candidates if item.lower() in lowered]

    def _fallback_resume(self, resume_text: str) -> ResumeAnalysis:
        skills = self._keywords(
            resume_text,
            [
                "python",
                "java",
                "javascript",
                "typescript",
                "react",
                "node.js",
                "sql",
                "docker",
                "kubernetes",
                "aws",
                "git",
                "rest",
                "graphql",
                "mongodb",
                "postgresql",
                "spring boot",
                "django",
                "flask",
                "c++",
            ],
        )
        topics = self._keywords(resume_text, KNOWN_TOPICS)
        return ResumeAnalysis(
            skills=skills,
            experience_years=None,
            tech_stack=skills,
            projects=[],
            education=[],
            keywords=skills + topics,
            gaps=[topic for topic in KNOWN_TOPICS[:6] if topic not in topics],
        )

    def _fallback_jd(self, jd_text: str) -> JDAnalysis:
        required = self._keywords(
            jd_text,
            [
                "javascript",
                "typescript",
                "python",
                "java",
                "react",
                "node.js",
                "sql",
                "postgresql",
                "mongodb",
                "docker",
                "kubernetes",
                "aws",
                "rest",
                "graphql",
                "html",
                "css",
                "git",
            ],
        )
        topics = self._keywords(jd_text, KNOWN_TOPICS)
        if not topics:
            topics = ["arrays", "strings", "hash-tables", "system-design", "behavioral"]

        lowered = jd_text.lower()
        if "senior" in lowered:
            experience = "5+"
        elif "mid" in lowered or "3+" in lowered:
            experience = "3-5"
        elif "1+" in lowered or "2+" in lowered or "0-2" in lowered:
            experience = "1-3"
        else:
            experience = "fresher"

        role_type = "software-engineer"
        if "full-stack" in lowered or "full stack" in lowered:
            role_type = "fullstack"
        elif "frontend" in lowered or "front-end" in lowered:
            role_type = "frontend"
        elif "backend" in lowered or "back-end" in lowered:
            role_type = "backend"
        elif "machine learning" in lowered or re.search(r"\bml\b", lowered) or "ai engineer" in lowered:
            role_type = "ml-engineer"
        elif "data engineer" in lowered:
            role_type = "data-engineer"
        elif "devops" in lowered or "sre" in lowered:
            role_type = "devops"
        elif "qa" in lowered or "quality" in lowered:
            role_type = "other"

        return JDAnalysis(
            required_skills=required,
            preferred_skills=[],
            experience_level=experience,
            role_type=role_type,
            keywords=required + topics,
            topics=topics,
        )

    def _fallback_code_feedback(self, request: CodeFeedbackRequest) -> CodeFeedbackResponse:
        passed_cases = sum(1 for result in request.test_results if result.get("passed"))
        total_cases = len(request.test_results)
        if request.passed:
            correctness = "correct"
            suggestions = ["All test cases passed. Consider edge cases and readability."]
        elif passed_cases:
            correctness = "partial"
            suggestions = [
                f"{passed_cases}/{total_cases} test cases passed.",
                "Check the failing inputs and handle edge cases.",
            ]
        else:
            correctness = "incorrect"
            suggestions = ["No test cases passed. Re-read the problem statement."]

        return CodeFeedbackResponse(
            correctness=correctness,
            suggestions=suggestions,
            edge_cases_missed=[],
        )

    def _fallback_prep_plan(
        self,
        resume_analysis: ResumeAnalysis,
        jd_analysis: JDAnalysis,
        total_weeks: int,
        experience_level: Optional[str] = None,
        company_topics: Optional[List[str]] = None,
        role_topics: Optional[List[str]] = None,
        role_title: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Deterministic placement plan with coherent, role-aligned weeks.

        Each week gets 2-3 tightly related topics so practice matches the
        week title (never a Linux week full of arrays problems).
        """
        # Classify the target title first. An incidental cloud skill in a JD
        # must not turn a Data Analyst (or ML Engineer) plan into a DevOps plan.
        patterns = {
            'analyst': r'\b(data analys\w*|analytics analyst|business intelligence|bi analyst|product analyst)\b',
            'ml': r'\b(ai|ml|artificial intelligence|machine learning|deep learning|data scien\w*|tensorflow|pytorch)\b',
            'data': r'\b(data engineer\w*|analytics engineer\w*|etl|spark|sql)\b',
            'devops': r'\b(devops|sre|site reliability|infrastructure|linux|bash|kubernetes|docker|aws)\b',
            'fullstack': r'\b(full ?stack|front ?end|react)\b',
            'backend': r'\b(back ?end|api|distributed|microservices?)\b',
        }
        def classify(text: str) -> Optional[str]:
            text = text.lower().replace('-', ' ')
            return next((key for key, pattern in patterns.items() if re.search(pattern, text)), None)

        requested_topics = list(role_topics or []) + list(jd_analysis.topics) + list(jd_analysis.required_skills)
        kind = classify(role_title or '') or classify(' '.join(requested_topics))

        # Curated week tracks so titles and practice stay aligned
        if kind == 'analyst':
            track = [
                ['sql', 'databases'], ['sql', 'data-cleaning'], ['statistics', 'python'],
                ['sql', 'product-metrics'], ['statistics', 'experimentation'],
                ['data-visualization', 'sql'], ['analytics', 'behavioral'],
                ['sql', 'mock-interview'],
            ]
        elif kind == 'devops':
            track = [
                ["linux", "bash"],
                ["linux", "networking"],
                ["devops", "git"],
                ["databases", "sql"],
                ["system-design", "networking"],
                ["devops", "linux"],
                ["behavioral", "system-design"],
                ["mock-interview", "behavioral"],
            ]
        elif kind == 'ml':
            track = [
                ["arrays", "python"],
                ["machine-learning", "python"],
                ["statistics", "machine-learning"],
                ["machine-learning", "databases"],
                ["sql", "machine-learning"],
                ["system-design", "machine-learning"],
                ["behavioral", "system-design"],
                ["mock-interview", "behavioral"],
            ]
        elif kind == 'data':
            track = [
                ["sql", "databases"],
                ["databases", "system-design"],
                ["sql", "arrays"],
                ["system-design", "databases"],
                ["devops", "sql"],
                ["behavioral", "system-design"],
                ["system-design", "sql"],
                ["mock-interview", "behavioral"],
            ]
        elif kind == 'fullstack':
            track = [
                ["arrays", "strings"],
                ["hash-tables", "trees"],
                ["system-design", "api-design"],
                ["databases", "sql"],
                ["system-design", "networking"],
                ["oop", "system-design"],
                ["behavioral", "system-design"],
                ["mock-interview", "behavioral"],
            ]
        elif kind == 'backend':
            track = [
                ["arrays", "strings"],
                ["hash-tables", "graphs"],
                ["system-design", "api-design"],
                ["databases", "sql"],
                ["concurrency", "system-design"],
                ["oop", "system-design"],
                ["behavioral", "system-design"],
                ["mock-interview", "behavioral"],
            ]
        else:
            # Default SWE placement track
            track = [
                ["arrays", "strings"],
                ["hash-tables", "linked-lists"],
                ["trees", "graphs"],
                ["dynamic-programming", "sorting"],
                ["system-design", "databases"],
                ["sql", "system-design"],
                ["behavioral", "oop"],
                ["mock-interview", "behavioral"],
            ]

        # Only add compact role/JD skills. Company-wide SWE tags, resume
        # history, and prose describing skill gaps aren't practice topics.
        analyst_extras = {'excel', 'power-bi', 'tableau', 'pandas', 'a/b-testing', 'data-modeling', 'forecasting'}
        seen = {t for week in track for t in week}
        extras = []
        for raw in requested_topics:
            topic = '-'.join(raw.strip().lower().split())
            if (len(topic) <= 40 and re.fullmatch(r'[a-z0-9+#./]+(?:-[a-z0-9+#./]+){0,3}', topic)
                    and topic not in seen and (kind != 'analyst' or topic in analyst_extras)):
                extras.append(topic)
                seen.add(topic)
        for week, extra in zip(track, extras):
            week.append(extra)

        # Scale depth by experience
        if experience_level in ("fresher", "1-3"):
            hours_base = 8
            desc_prefix = "Build fundamentals"
            objective_prefix = "Learn core"
        elif experience_level in ("3-5", "5+"):
            hours_base = 10
            desc_prefix = "Deepen advanced patterns and interview speed"
            objective_prefix = "Master advanced"
        else:
            hours_base = 8
            desc_prefix = "Build confidence"
            objective_prefix = "Practice"

        weekly_plan = []
        for week in range(1, total_weeks + 1):
            week_topics = track[(week - 1) % len(track)]
            primary = week_topics[0]
            label = primary.replace("-", " ").title()
            secondary = ", ".join(t.replace("-", " ") for t in week_topics[1:])
            title = f"Week {week}: {label}" if not secondary else f"Week {week}: {label} + {week_topics[1].replace('-', ' ').title()}"
            description = (
                f"{desc_prefix} in {label.lower()}"
                + (f" with {secondary}" if secondary else "")
                + " through targeted practice and review."
            )
            objectives = [
                f"{objective_prefix} {label.lower()} concepts and patterns",
            ]
            for t in week_topics:
                objectives.append(f"Complete focused {t.replace('-', ' ')} practice problems")
            objectives.append("Review mistakes and note key takeaways")
            weekly_plan.append(
                {
                    "week_number": week,
                    "title": title,
                    "description": description,
                    "topics": week_topics,
                    "learning_objectives": objectives[:5],
                    "estimated_hours": hours_base + (week % 3),
                    "question_counts": {t: 4 for t in week_topics},
                }
            )

        focus_areas = {}
        planned = dict.fromkeys(topic for week in weekly_plan for topic in week['topics'])
        for index, topic in enumerate(list(planned)[:10]):
            focus_areas[topic] = max(10 - index, 1)
        if not focus_areas:
            focus_areas = {"arrays": 8, "system-design": 7, "behavioral": 6}
        return {"focus_areas": focus_areas, "weekly_plan": weekly_plan}

    def _fallback_exam_feedback(self, exam_data: Dict[str, Any]) -> Dict[str, Any]:
        score = float(exam_data.get("overall_score", 0) or 0)
        topic_scores: Dict[str, Any] = exam_data.get("topic_scores", {}) or {}
        strengths = [topic for topic, value in topic_scores.items() if float(value) >= 80]
        weaknesses = [topic for topic, value in topic_scores.items() if float(value) < 60]

        if score >= 80:
            feedback = "Excellent performance. Keep reinforcing weak spots."
        elif score >= 60:
            feedback = "Solid effort. A few focused sessions will raise your score."
        else:
            feedback = "Keep practicing. Focus on fundamentals and timed problem solving."

        recommendations = [
            f"Practice more {topic.replace('-', ' ')} problems" for topic in weaknesses[:3]
        ] or ["Review incorrect solutions and attempt a new mock exam."]

        return {
            "feedback": feedback,
            "strengths": strengths,
            "weaknesses": weaknesses,
            "recommendations": recommendations,
            "topic_priority": {topic: 8 for topic in weaknesses},
        }


_ai_service: Optional[AIService] = None


def get_ai_service() -> AIService:
    global _ai_service
    if _ai_service is None:
        _ai_service = AIService()
    return _ai_service
