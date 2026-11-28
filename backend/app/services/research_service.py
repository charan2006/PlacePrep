"""Real-world company/role research and interview question sourcing.

Uses live web search (Tavily when configured, Wikipedia as free fallback)
grounded by the OpenCode LLM to:
- verify a company exists and pull interview-focused facts
- suggest roles for any company
- generate difficulty-matched interview questions from real-world sources
"""
from __future__ import annotations

import logging
import re
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional
from uuid import UUID, uuid4

import httpx

from app.core.config import get_settings
from app.db.supabase import get_supabase_admin
from app.models.company import Company, CompanyResearch, Role, RoleSuggestion
from app.services.ai_service import get_ai_service

logger = logging.getLogger(__name__)

# Experience level → preferred question difficulties (user's "difficulty")
DIFFICULTY_BY_EXPERIENCE: Dict[str, List[str]] = {
    "fresher": ["easy", "easy", "medium"],
    "1-3": ["easy", "medium", "medium"],
    "3-5": ["medium", "medium", "hard"],
    "5+": ["medium", "hard", "hard"],
}

# AI-generated question cache TTL
QUESTION_CACHE_DAYS = 14

VALID_LEVELS = {"intern", "junior", "mid", "senior", "staff", "principal"}

# Wikimedia requires a descriptive User-Agent with contact info.
# Without it they return 403 "Please respect our robot policy".
_WIKI_USER_AGENT = (
    "PlacePrep/1.0 (https://github.com/local/placeprep; contact@placeprep.local) "
    "python-httpx"
)

# After a Wikipedia 403, skip further wiki calls for a short window to avoid log spam.
_wiki_backoff_until = 0.0


def _slugify(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.strip().lower()).strip("-")
    return slug or f"company-{uuid4().hex[:8]}"


def _level_from_title(title: str, experience_level: Optional[str] = None) -> str:
    lowered = title.lower()
    if "intern" in lowered:
        return "intern"
    if any(k in lowered for k in ("staff", "principal", "architect")):
        return "staff" if "principal" not in lowered else "principal"
    if "senior" in lowered or re.search(r"\bsr\b", lowered):
        return "senior"
    if any(k in lowered for k in ("junior", "grad", "new grad", "associate")):
        return "junior"
    if experience_level in ("fresher",):
        return "junior"
    if experience_level in ("5+",):
        return "senior"
    if experience_level in ("3-5",):
        return "mid"
    return "mid"


class ResearchService:
    def __init__(self):
        self.settings = get_settings()
        self.supabase = get_supabase_admin()
        self.ai = get_ai_service()

    # ------------------------------------------------------------------
    # Web search
    # ------------------------------------------------------------------
    async def web_search(self, query: str, max_results: int = 5) -> List[Dict[str, str]]:
        """Search the live web. Tavily when keyed, else Wikipedia open search.

        Returns [] immediately when neither backend is usable so offline
        paths (common role catalog, topic bank) stay silent and fast.
        """
        global _wiki_backoff_until
        results: List[Dict[str, str]] = []
        has_tavily = bool(self.settings.TAVILY_API_KEY)

        if has_tavily:
            try:
                async with httpx.AsyncClient(timeout=15.0) as client:
                    response = await client.post(
                        "https://api.tavily.com/search",
                        json={
                            "api_key": self.settings.TAVILY_API_KEY,
                            "query": query,
                            "max_results": max_results,
                            "search_depth": "basic",
                            "include_answer": False,
                        },
                    )
                    response.raise_for_status()
                    payload = response.json()
                    for item in payload.get("results", [])[:max_results]:
                        results.append(
                            {
                                "title": item.get("title") or "",
                                "url": item.get("url") or "",
                                "content": (item.get("content") or "")[:2000],
                            }
                        )
                    if results:
                        return results
            except Exception as exc:
                logger.warning("Tavily search failed: %s", exc)

        # Free fallback: Wikipedia (good enough to verify real companies)
        # Skip while in backoff after a 403 robot-policy block.
        import time as _time

        if _time.time() < _wiki_backoff_until:
            return results
        try:
            async with httpx.AsyncClient(
                timeout=15.0,
                headers={
                    "User-Agent": _WIKI_USER_AGENT,
                    "Api-User-Agent": _WIKI_USER_AGENT,
                    "Accept": "application/json",
                },
            ) as client:
                response = await client.get(
                    "https://en.wikipedia.org/w/api.php",
                    params={
                        "action": "query",
                        "list": "search",
                        "srsearch": query,
                        "format": "json",
                        "srlimit": max_results,
                    },
                )
                response.raise_for_status()
                for item in response.json().get("query", {}).get("search", []):
                    snippet = re.sub(r"<[^>]+>", "", item.get("snippet", ""))
                    results.append(
                        {
                            "title": item.get("title", ""),
                            "url": (
                                "https://en.wikipedia.org/wiki/"
                                + item.get("title", "").replace(" ", "_")
                            ),
                            "content": snippet,
                        }
                    )
        except httpx.HTTPStatusError as exc:
            status = exc.response.status_code
            if status in (403, 429):
                # Back off so we don't hammer Wikipedia / spam logs.
                _wiki_backoff_until = _time.time() + 300
                logger.warning(
                    "Wikipedia search blocked (HTTP %s); backing off 5m. %s",
                    status,
                    "Configure TAVILY_API_KEY for reliable web research.",
                )
            else:
                logger.warning("Wikipedia search failed: %s", exc)
        except Exception as exc:
            logger.warning("Wikipedia search failed: %s", exc)

        return results

    # ------------------------------------------------------------------
    # Company resolve / search
    # ------------------------------------------------------------------
    async def find_company_in_db(self, name: str) -> Optional[Company]:
        result = (
            self.supabase.table("companies")
            .select("*")
            .eq("is_active", True)
            .ilike("name", f"%{name.strip()}%")
            .limit(1)
            .execute()
        )
        if result.data:
            return Company(**result.data[0])

        # Exact slug match as secondary attempt
        result = (
            self.supabase.table("companies")
            .select("*")
            .eq("slug", _slugify(name))
            .limit(1)
            .execute()
        )
        if result.data:
            return Company(**result.data[0])
        return None

    async def resolve_company(self, name: str) -> tuple[Company, CompanyResearch, bool]:
        """Verify a real-world company via web+LLM and upsert it into the DB.

        Returns (company, research, is_new).
        """
        name = name.strip()
        if not name:
            raise ValueError("Company name is required")

        existing = await self.find_company_in_db(name)
        # Known company → skip live research (Wikipedia/LLM) so generate stays fast.
        if existing:
            research = CompanyResearch(
                is_real=True,
                canonical_name=existing.name,
                industry=None,
                hq=None,
                website_url=existing.website_url,
                description=existing.description,
                interview_process=existing.interview_process or {},
                known_topics=existing.known_topics or [],
                difficulty_calibration=existing.difficulty_calibration or {},
                sources=[],
                confidence=0.75,
            )
            return existing, research, False

        research = await self.research_company(name)

        if not research.is_real:
            raise ValueError(
                f'"{name}" could not be verified as a real company. '
                "Check the spelling or try the official company name."
            )

        # Create a new company row for any real-world company the user enters
        slug = _slugify(research.canonical_name or name)
        slug_result = (
            self.supabase.table("companies").select("id").eq("slug", slug).execute()
        )
        if slug_result.data:
            slug = f"{slug}-{uuid4().hex[:6]}"

        row = {
            "name": research.canonical_name or name,
            "slug": slug,
            "description": research.description,
            "interview_process": research.interview_process or {},
            "known_topics": research.known_topics or [],
            "difficulty_calibration": research.difficulty_calibration or {},
            "website_url": research.website_url,
            "is_active": True,
        }
        created = self.supabase.table("companies").insert(row).execute()
        if not created.data:
            raise RuntimeError("Failed to save company")
        return Company(**created.data[0]), research, True

    async def research_company(self, name: str) -> CompanyResearch:
        """Pull real-world company facts using web search + OpenCode LLM."""
        snippets: List[Dict[str, str]] = []
        # Skip live search when neither Tavily nor Wikipedia is useful/allowed;
        # still try Wikipedia once when no Tavily key (fixed UA + backoff inside).
        try:
            snippets = await self.web_search(
                f"{name} company official site industry headquarters interview process",
                max_results=5,
            )
        except Exception as exc:
            logger.debug("Company web search failed: %s", exc)
        context = "\n\n".join(
            f"[{s['title']}]({s['url']})\n{s['content']}" for s in snippets
        ) or "(no web results — rely on model knowledge only)"

        # Offline path: no LLM → use wiki snippets / local company row only.
        if not self.ai.available:
            if snippets:
                return CompanyResearch(
                    is_real=True,
                    canonical_name=name,
                    description=snippets[0].get("content", "")[:300] or None,
                    website_url=snippets[0].get("url"),
                    sources=[s["url"] for s in snippets if s.get("url")],
                    confidence=0.55,
                )
            known = await self.find_company_in_db(name)
            if known:
                return CompanyResearch(
                    is_real=True,
                    canonical_name=known.name,
                    description=known.description,
                    website_url=known.website_url,
                    known_topics=known.known_topics,
                    interview_process=known.interview_process,
                    confidence=0.7,
                )
            return CompanyResearch(
                is_real=True,
                canonical_name=name,
                confidence=0.4,
            )

        prompt = f"""Verify and research this company using the web context. Return JSON only.

Company query: {name}

Web context:
{context}

Return JSON with:
- is_real: boolean — true only if this is a real registered company/organization
- canonical_name: official company name
- industry: industry or null
- hq: headquarters city/country or null
- website_url: official website URL or null
- description: 1-2 sentence company summary or null
- interview_process: object describing typical interview rounds for software roles (keys like rounds: string[], notes: string) — empty object if unknown
- known_topics: array of 4-10 interview topics this company is known for (e.g. "arrays", "system-design", "graphs")
- difficulty_calibration: object like {{"coding": "medium", "system-design": "hard"}} or empty
- confidence: number 0-1 how confident you are this is the real company"""

        try:
            data = self._parse_json(await self.ai._call_llm(prompt, 0.2, json_mode=True))
            if isinstance(data, dict):
                research = CompanyResearch(
                    is_real=bool(data.get("is_real", True)),
                    canonical_name=str(data.get("canonical_name") or name),
                    industry=data.get("industry"),
                    hq=data.get("hq"),
                    website_url=data.get("website_url"),
                    description=data.get("description"),
                    interview_process=data.get("interview_process") or {},
                    known_topics=[str(t) for t in (data.get("known_topics") or [])][:10],
                    difficulty_calibration=data.get("difficulty_calibration") or {},
                    sources=[s["url"] for s in snippets if s.get("url")],
                    confidence=float(data.get("confidence", 0.6)),
                )
                return research
        except Exception as exc:
            logger.info("Company research LLM fallback: %s", exc)

        # LLM unavailable: accept the company if web found something, else low confidence
        if snippets:
            return CompanyResearch(
                is_real=True,
                canonical_name=name,
                description=snippets[0].get("content", "")[:300] or None,
                website_url=snippets[0].get("url"),
                sources=[s["url"] for s in snippets if s.get("url")],
                confidence=0.55,
            )
        # Offline fallback: still allow well-known seed companies
        known = await self.find_company_in_db(name)
        if known:
            return CompanyResearch(
                is_real=True,
                canonical_name=known.name,
                description=known.description,
                website_url=known.website_url,
                known_topics=known.known_topics,
                interview_process=known.interview_process,
                confidence=0.7,
            )
        return CompanyResearch(
            is_real=True,
            canonical_name=name,
            confidence=0.4,
        )

    async def search_companies(self, query: str, limit: int = 8) -> List[Company]:
        """Local company suggestions for the search bar (fast, free)."""
        query = query.strip()
        if not query:
            return []
        result = (
            self.supabase.table("companies")
            .select("*")
            .eq("is_active", True)
            .ilike("name", f"%{query}%")
            .order("name")
            .limit(limit)
            .execute()
        )
        return [Company(**row) for row in result.data]

    # ------------------------------------------------------------------
    # Roles
    # ------------------------------------------------------------------
    # Common technical role titles companies hire for (multi-track catalog).
    _COMMON_ROLE_TITLES: List[tuple[str, str, List[str]]] = [
        ("Software Engineer", "mid", ["arrays", "system-design", "behavioral"]),
        ("SDE Intern", "intern", ["arrays", "oops", "sql"]),
        ("Junior Software Engineer", "junior", ["arrays", "strings", "sql"]),
        ("Senior Software Engineer", "senior", ["system-design", "arrays", "behavioral"]),
        ("Full Stack Engineer", "mid", ["javascript", "api-design", "system-design"]),
        ("Backend Engineer", "mid", ["api-design", "databases", "system-design"]),
        ("Frontend Engineer", "mid", ["javascript", "react", "system-design"]),
        ("Mobile Engineer", "mid", ["mobile", "system-design", "javascript"]),
        ("ML Engineer", "mid", ["machine-learning", "python", "statistics"]),
        ("Machine Learning Engineer", "mid", ["machine-learning", "deep-learning", "python"]),
        ("AI Engineer", "mid", ["machine-learning", "python", "system-design"]),
        ("Data Engineer", "mid", ["sql", "data-modeling", "system-design"]),
        ("Data Scientist", "mid", ["statistics", "python", "machine-learning"]),
        ("DevOps Engineer", "mid", ["linux", "ci-cd", "system-design"]),
        ("SRE", "mid", ["linux", "system-design", "networking"]),
        ("QA Engineer", "mid", ["testing", "automation", "system-design"]),
        ("Security Engineer", "mid", ["security", "networking", "system-design"]),
        ("Embedded Engineer", "mid", ["c", "embedded", "system-design"]),
        ("Site Reliability Engineer", "mid", ["linux", "system-design", "networking"]),
        ("Platform Engineer", "mid", ["linux", "ci-cd", "system-design"]),
        ("Cloud Engineer", "mid", ["cloud", "linux", "system-design"]),
        ("Database Administrator", "mid", ["sql", "databases", "system-design"]),
        ("Network Engineer", "mid", ["networking", "linux", "system-design"]),
        ("Product Manager", "mid", ["product-strategy", "analytics", "behavioral"]),
        ("Technical Program Manager", "mid", ["project-management", "system-design", "behavioral"]),
        ("Solutions Architect", "senior", ["system-design", "cloud", "behavioral"]),
        ("Software Development Engineer in Test", "mid", ["testing", "automation", "arrays"]),
        ("Applied Scientist", "mid", ["machine-learning", "statistics", "python"]),
        ("Research Scientist", "senior", ["machine-learning", "research", "python"]),
        ("Business Intelligence Engineer", "mid", ["sql", "analytics", "data-modeling"]),
        ("Analytics Engineer", "mid", ["sql", "dbt", "data-modeling"]),
        ("Game Engineer", "mid", ["c++", "algorithms", "system-design"]),
        ("AR/VR Engineer", "mid", ["computer-graphics", "3d", "system-design"]),
        ("Robotics Engineer", "mid", ["c++", "control-systems", "system-design"]),
        ("Blockchain Engineer", "mid", ["cryptography", "distributed-systems", "system-design"]),
        ("Sales Engineer", "mid", ["system-design", "communication", "technical-writing"]),
        ("Developer Advocate", "mid", ["communication", "technical-writing", "javascript"]),
        ("Site Engineer", "mid", ["system-design", "linux", "networking"]),
        ("Infrastructure Engineer", "mid", ["linux", "system-design", "ci-cd"]),
        ("Systems Engineer", "mid", ["operating-systems", "networking", "system-design"]),
        ("Software Engineer Intern", "intern", ["arrays", "oops", "sql"]),
        ("Graduate Software Engineer", "junior", ["arrays", "strings", "sql"]),
        ("Machine Learning Intern", "intern", ["python", "statistics", "ml-basics"]),
        ("Data Engineer Intern", "intern", ["sql", "python", "data-modeling"]),
        ("DevOps Intern", "intern", ["linux", "ci-cd", "bash"]),
        ("QA Intern", "intern", ["testing", "automation", "sql"]),
    ]

    # Role-like phrases we can scrape from web snippets without an LLM
    _ROLE_TITLE_PATTERNS = [
        r"\bSoftware Engineer(?:\s+(?:II|III|IV|2|3|4))?\b",
        r"\bSDE(?:\s+(?:I|II|III|1|2|3))?\b",
        r"\bFull[\s-]?Stack\s+Engineer\b",
        r"\bBackend\s+Engineer\b",
        r"\bFrontend\s+Engineer\b",
        r"\bFront[\s-]?End\s+Engineer\b",
        r"\bBack[\s-]?End\s+Engineer\b",
        r"\bMobile\s+Engineer\b",
        r"\bAndroid\s+Engineer\b",
        r"\biOS\s+Engineer\b",
        r"\bMachine\s+Learning\s+Engineer\b",
        r"\bML\s+Engineer\b",
        r"\bAI\s+Engineer\b",
        r"\bDeep\s+Learning\s+Engineer\b",
        r"\bNLP\s+Engineer\b",
        r"\bComputer\s+Vision\s+Engineer\b",
        r"\bData\s+Engineer\b",
        r"\bData\s+Scientist\b",
        r"\bData\s+Analyst\b",
        r"\bAnalytics\s+Engineer\b",
        r"\bBusiness\s+Intelligence\s+Engineer\b",
        r"\bDevOps\s+Engineer\b",
        r"\bSRE\b|\bSite\s+Reliability\s+Engineer\b",
        r"\bPlatform\s+Engineer\b",
        r"\bCloud\s+Engineer\b",
        r"\bInfrastructure\s+Engineer\b",
        r"\bQA\s+Engineer\b|\bQuality\s+Assurance\s+Engineer\b",
        r"\bSDET\b|\bSoftware\s+Development\s+Engineer\s+in\s+Test\b",
        r"\bSecurity\s+Engineer\b",
        r"\bNetwork\s+Engineer\b",
        r"\bEmbedded\s+Engineer\b",
        r"\bSystems\s+Engineer\b",
        r"\bProduct\s+Manager\b",
        r"\bTechnical\s+Program\s+Manager\b",
        r"\bSolutions\s+Architect\b",
        r"\bApplied\s+Scientist\b",
        r"\bResearch\s+Scientist\b",
        r"\bGame\s+Engineer\b",
        r"\bRobotics\s+Engineer\b",
        r"\bBlockchain\s+Engineer\b",
        r"\bSales\s+Engineer\b",
        r"\bDeveloper\s+Advocate\b",
        r"\bGraduate\s+Software\s+Engineer\b",
        r"\bSoftware\s+Engineer\s+Intern\b",
        r"\bML\s+Intern\b|\bMachine\s+Learning\s+Intern\b",
    ]

    @classmethod
    def _common_role_catalog(cls) -> List[RoleSuggestion]:
        return [
            RoleSuggestion(title=title, level=level, focus_areas=list(areas))
            for title, level, areas in cls._COMMON_ROLE_TITLES
        ]

    @staticmethod
    def _extract_roles_from_text(text: str) -> List[RoleSuggestion]:
        """Pull role titles out of free text without an LLM."""
        if not text:
            return []
        found: dict[str, RoleSuggestion] = {}
        for pattern in ResearchService._ROLE_TITLE_PATTERNS:
            for match in re.finditer(pattern, text, flags=re.IGNORECASE):
                title = re.sub(r"\s+", " ", match.group(0)).strip()
                # Preserve known acronyms / brand casing after title-casing words
                title = " ".join(w.capitalize() for w in title.split())
                word_fixes = {
                    "ml": "ML",
                    "ai": "AI",
                    "ios": "iOS",
                    "qa": "QA",
                    "sre": "SRE",
                    "sde": "SDE",
                    "sdet": "SDET",
                    "nlp": "NLP",
                    "devops": "DevOps",
                    "ar": "AR",
                    "vr": "VR",
                    "bi": "BI",
                    "dbt": "dbt",
                }
                words = []
                for w in title.split():
                    words.append(word_fixes.get(w.lower(), w))
                title = " ".join(words)
                key = title.lower()
                if key in found or len(title) < 3 or len(title) > 80:
                    continue
                level = _level_from_title(title)
                # Match focus areas from common catalog when possible
                focus = ["arrays", "system-design", "behavioral"]
                for c_title, _c_level, c_areas in ResearchService._COMMON_ROLE_TITLES:
                    if c_title.lower() == key or c_title.lower() in key or key in c_title.lower():
                        focus = list(c_areas)
                        break
                found[key] = RoleSuggestion(
                    title=title, level=level, focus_areas=focus
                )
        return list(found.values())

    @classmethod
    def _merge_with_common_catalog(cls, items: List[RoleSuggestion]) -> List[RoleSuggestion]:
        """Ensure multi-track roles always appear alongside company-specific ones."""
        seen = {(r.title.strip().lower(), r.level) for r in items}
        # Also treat same title (any level) as present to avoid noisy duplicates
        seen_titles = {r.title.strip().lower() for r in items}
        merged = list(items)
        for common in cls._common_role_catalog():
            if common.title.lower() in seen_titles:
                continue
            key = (common.title.lower(), common.level)
            if key in seen:
                continue
            merged.append(common)
            seen.add(key)
            seen_titles.add(common.title.lower())
        return merged

    async def _persist_company_roles(
        self,
        company_id: Optional[UUID],
        roles: List[RoleSuggestion],
        limit: int = 25,
    ) -> None:
        """Save discovered roles so the company catalog grows over time."""
        if not company_id or not roles:
            return
        existing = (
            self.supabase.table("roles")
            .select("title")
            .eq("company_id", str(company_id))
            .limit(200)
            .execute()
        )
        existing_titles = {(row.get("title") or "").lower() for row in existing.data}
        inserted = 0
        for role in roles:
            if inserted >= limit:
                break
            title = (role.title or "").strip()
            if not title or title.lower() in existing_titles:
                continue
            level = role.level if role.level in VALID_LEVELS else _level_from_title(title)
            try:
                self.supabase.table("roles").insert(
                    {
                        "company_id": str(company_id),
                        "title": title,
                        "level": level,
                        "focus_areas": (role.focus_areas or [])[:8],
                        "description": role.description,
                    }
                ).execute()
                existing_titles.add(title.lower())
                inserted += 1
            except Exception as exc:
                logger.debug("Skip persist role %s: %s", title, exc)

    async def _load_company_roles(self, company_id: Optional[UUID]) -> List[RoleSuggestion]:
        """Every role stored for this company (unfiltered catalog)."""
        if not company_id:
            return []
        existing = (
            self.supabase.table("roles")
            .select("*")
            .eq("company_id", str(company_id))
            .order("title")
            .limit(200)
            .execute()
        )
        return [
            RoleSuggestion(
                title=row["title"],
                level=row.get("level") or "mid",
                focus_areas=row.get("focus_areas") or [],
                description=row.get("description"),
            )
            for row in existing.data
        ]

    @staticmethod
    def _filter_role_suggestions(
        items: List[RoleSuggestion], query: str
    ) -> List[RoleSuggestion]:
        q = query.strip().lower()
        if not q:
            return items
        matched = [
            r
            for r in items
            if q in r.title.lower() or q in (r.description or "").lower()
        ]
        if not matched:
            matched = [
                r for r in items if any(q in area for area in r.focus_areas)
            ]
        return matched

    @staticmethod
    def _merge_role_suggestions(
        primary: List[RoleSuggestion],
        secondary: List[RoleSuggestion],
        query: str = "",
    ) -> List[RoleSuggestion]:
        """Dedupe by title+level, primary first, query-filtered secondary."""
        seen: set[tuple[str, str]] = set()
        merged: List[RoleSuggestion] = []
        for item in list(primary) + list(secondary):
            key = (item.title.strip().lower(), item.level)
            if key in seen:
                continue
            seen.add(key)
            merged.append(item)
        if query.strip():
            filtered = ResearchService._filter_role_suggestions(merged, query)
            if filtered:
                return filtered
        return merged

    async def research_role(
        self,
        company_name: str,
        title: str,
        known_topics: Optional[List[str]] = None,
    ) -> tuple[List[str], Optional[str], List[str]]:
        """Live-web technical research for a role.

        Returns (focus_areas, description, sources).
        """
        queries = [
            f"{company_name} {title} interview questions technical topics".strip(),
            f"{title} job responsibilities skills interview process".strip(),
        ]
        snippets: List[Dict[str, str]] = []
        # Live web only when it can feed an LLM (or Tavily is keyed).
        if self.ai.available or self.settings.TAVILY_API_KEY:
            for query in queries:
                snippets.extend(await self.web_search(query, max_results=4))
                if len(snippets) >= 6:
                    break

        search_context = "\n".join(
            f"- {s['title']}: {s['content'][:400]}" for s in snippets[:8]
        )
        company_topics = ", ".join(known_topics or []) or "n/a"

        # Without an LLM, skip the prompt and go straight to heuristics.
        if not self.ai.available:
            sources = list(
                dict.fromkeys(s.get("url") or "" for s in snippets if s.get("url"))
            )
            return self._heuristic_role_focus(title, known_topics, sources)

        prompt = f"""Extract real technical interview focus for this role. Return JSON only.

Company: {company_name or "Any"}
Role: {title}
Company known topics: {company_topics}
Web research:
{search_context or "(none)"}

Return JSON:
{{
  "focus_areas": ["topic-slug", ...],
  "description": "one short line about the role",
  "sources": ["url", ...]
}}
focus_areas must be 4-8 technical interview slugs (arrays, system-design, sql, react, ml, behavioral, ...).
Prefer topics actually used at this company/role per the web research."""

        sources = list(dict.fromkeys(s.get("url") or "" for s in snippets if s.get("url")))
        try:
            data = self._parse_json(await self.ai._call_llm(prompt, 0.3, json_mode=True))
            if isinstance(data, dict):
                areas = [
                    str(t).strip().lower()
                    for t in (data.get("focus_areas") or [])
                    if str(t).strip()
                ][:8]
                description = (
                    str(data.get("description")).strip()
                    if data.get("description")
                    else None
                )
                if data.get("sources"):
                    sources = [str(u) for u in data["sources"] if str(u).strip()][:8]
                if areas:
                    # Merge company interview topics for grounding
                    for topic in known_topics or []:
                        slug = str(topic).strip().lower().replace(" ", "-")
                        if slug and slug not in areas and len(areas) < 8:
                            areas.append(slug)
                    return areas, description, sources
        except Exception as exc:
            logger.info("Role research fallback: %s", exc)

        return self._heuristic_role_focus(title, known_topics, sources)

    @staticmethod
    def _heuristic_role_focus(
        title: str,
        known_topics: Optional[List[str]],
        sources: Optional[List[str]] = None,
    ) -> tuple[List[str], Optional[str], List[str]]:
        """Deterministic focus areas from role title + company topics (no AI)."""
        lowered = (title or "").lower()
        heuristic: List[str] = []
        title_map = [
            (("frontend", "react", "ui"), ["javascript", "react", "css", "system-design"]),
            (("backend", "server", "api"), ["api-design", "databases", "system-design"]),
            (("full", "stack"), ["javascript", "system-design", "databases"]),
            (("data engineer",), ["sql", "data-modeling", "system-design"]),
            (("data scientist", "ml", "machine learning", "ai"), ["machine-learning", "python", "statistics"]),
            (("devops", "sre", "platform"), ["linux", "ci-cd", "system-design"]),
            (("qa", "sdet", "test"), ["testing", "automation", "system-design"]),
            (("security",), ["security", "networking", "system-design"]),
            (("mobile", "android", "ios"), ["mobile", "system-design", "javascript"]),
            (("embedded", "hardware"), ["c", "embedded", "system-design"]),
        ]
        for keys, areas in title_map:
            if any(k in lowered for k in keys):
                heuristic.extend(areas)
                break
        if not heuristic:
            heuristic = ["arrays", "system-design", "behavioral"]
        for topic in known_topics or []:
            slug = str(topic).strip().lower().replace(" ", "-")
            if slug and slug not in heuristic and len(heuristic) < 8:
                heuristic.append(slug)
        return heuristic[:8], None, list(sources or [])

    async def suggest_roles(
        self,
        company_name: str,
        query: str = "",
        company_id: Optional[UUID] = None,
    ) -> List[RoleSuggestion]:
        """All roles for a company: DB catalog + web scrape + optional LLM.

        Works without AI keys: extracts roles from web snippets and always
        merges a multi-track common catalog (SWE, ML, data, QA, DevOps, etc.).
        """
        seeded = await self._load_company_roles(company_id)
        local_hits = self._filter_role_suggestions(seeded, query)

        # Web is optional enrichment. Without Tavily (and with Wikipedia often
        # blocking bots) we skip it and rely on DB + the multi-track catalog.
        need_web = bool(self.settings.TAVILY_API_KEY)
        web_roles: List[RoleSuggestion] = []
        if need_web:
            if company_name:
                search_queries = [
                    f"{company_name} {query} job titles careers roles".strip(),
                    f"{company_name} careers software data engineering roles",
                    f"{company_name} job openings engineer scientist manager",
                ]
            else:
                search_queries = [
                    f"{query} job titles careers roles".strip()
                    or "software data engineering job roles",
                    "common software engineering job titles careers",
                ]

            snippets: List[Dict[str, str]] = []
            for sq in search_queries[:3]:
                try:
                    snippets.extend(await self.web_search(sq, max_results=4))
                except Exception as exc:
                    logger.debug("web_search failed for %s: %s", sq, exc)
                if len(snippets) >= 8:
                    break

            # 1) Scrape role titles from snippets (no AI required)
            blob = "\n".join(
                f"{s.get('title', '')}\n{s.get('content', '')}" for s in snippets
            )
            web_roles.extend(self._extract_roles_from_text(blob))

            known_topics: List[str] = []
            if company_id:
                company_row = (
                    self.supabase.table("companies")
                    .select("known_topics")
                    .eq("id", str(company_id))
                    .limit(1)
                    .execute()
                )
                if company_row.data:
                    known_topics = company_row.data[0].get("known_topics") or []

            # 2) LLM enrichment when available
            if self.ai.available:
                prompt = f"""List ALL real job roles at this company for interview prep search. Return JSON only.

Company: {company_name or "Any company"}
User search: {query or "(browse every common role at this company)"}
Company known topics: {", ".join(known_topics) or "n/a"}
Web snippets:
{chr(10).join(f"- {s['title']}: {s['content'][:300]}" for s in snippets) or "(none)"}

Include EVERY role family this company hires for — not only software/ML:
SWE/SDE, frontend/backend/fullstack, mobile, data engineer, data scientist,
QA, DevOps/SRE, security, embedded, product manager, TPM, solutions architect,
applied scientist, etc.

Return a JSON array of 10-20 objects:
- title: role title as companies post it
- level: intern|junior|mid|senior|staff|principal
- focus_areas: 4-8 technical interview topic slugs
- description: one short line about the role"""

                try:
                    data = self._parse_json(await self.ai._call_llm(prompt, 0.3, json_mode=True))
                    items = data if isinstance(data, list) else data.get("roles", [])
                    for item in items:
                        if not isinstance(item, dict) or not item.get("title"):
                            continue
                        title = str(item["title"]).strip()
                        if not title:
                            continue
                        level = str(item.get("level") or "mid").lower()
                        if level not in VALID_LEVELS:
                            level = _level_from_title(title)
                        areas = [
                            str(t).strip().lower()
                            for t in (item.get("focus_areas") or [])
                            if str(t).strip()
                        ][:8]
                        for topic in known_topics:
                            slug = str(topic).strip().lower().replace(" ", "-")
                            if slug and slug not in areas and len(areas) < 8:
                                areas.append(slug)
                        if not areas:
                            areas = ["arrays", "system-design", "behavioral"]
                        web_roles.append(
                            RoleSuggestion(
                                title=title,
                                level=level,
                                focus_areas=areas,
                                description=(
                                    str(item["description"]).strip()
                                    if item.get("description")
                                    else None
                                ),
                            )
                        )
                except Exception as exc:
                    logger.info("Role suggestion LLM fallback: %s", exc)
            elif not web_roles:
                # No Tavily + no AI: still extract titles from any wiki hits,
                # then fall through to the common catalog merge below.
                pass

        # Company-specific first, then live discoveries
        primary = local_hits if query.strip() else seeded
        merged = self._merge_role_suggestions(primary, web_roles, query="")

        # Always ensure multi-track roles are available for this company
        if company_id or company_name:
            if not query.strip():
                merged = self._merge_with_common_catalog(merged)
            else:
                # Keep query hits, but if weak, widen with common catalog filter
                filtered = self._filter_role_suggestions(merged, query)
                if filtered:
                    merged = filtered
                else:
                    merged = self._filter_role_suggestions(
                        self._merge_with_common_catalog(merged), query
                    ) or self._filter_role_suggestions(
                        self._common_role_catalog(), query
                    )
        elif not query.strip():
            merged = self._merge_with_common_catalog(merged)

        # Persist newly discovered company roles (best-effort)
        if company_id and not query.strip():
            try:
                await self._persist_company_roles(company_id, merged)
            except Exception as exc:
                logger.debug("persist company roles failed: %s", exc)

        if query.strip():
            if merged:
                return merged[:80]
            if seeded:
                return seeded[:50]
            return self._filter_role_suggestions(self._common_role_catalog(), query) or (
                self._common_role_catalog()
            )

        if merged:
            return merged[:120]

        return self._common_role_catalog()

    @staticmethod
    def _default_role_catalog() -> List[RoleSuggestion]:
        """Fallback multi-track catalog when nothing else is available."""
        return ResearchService._common_role_catalog()

    async def resolve_role(
        self,
        company_id: UUID,
        title: str,
        level: Optional[str] = None,
        experience_level: Optional[str] = None,
        focus_areas: Optional[List[str]] = None,
    ) -> Role:
        """Create or fetch a role; enrich focus_areas with live technical research."""
        title = title.strip()
        if not title:
            raise ValueError("Role title is required")
        resolved_level = level or _level_from_title(title, experience_level)

        company_row = (
            self.supabase.table("companies")
            .select("*")
            .eq("id", str(company_id))
            .limit(1)
            .execute()
        )
        company_name = company_row.data[0]["name"] if company_row.data else ""
        known_topics = (
            list(company_row.data[0].get("known_topics") or [])
            if company_row.data
            else []
        )

        existing = (
            self.supabase.table("roles")
            .select("*")
            .eq("company_id", str(company_id))
            .ilike("title", title)
            .limit(1)
            .execute()
        )
        row = existing.data[0] if existing.data else None

        # Real-time technical research when focus areas are missing/thin
        # or caller didn't supply them (or supplied a thin list).
        supplied = [str(a).strip().lower() for a in (focus_areas or []) if str(a).strip()]
        needs_research = len(supplied) < 3 or (row and len(row.get("focus_areas") or []) < 3)
        researched_areas: List[str] = []
        description: Optional[str] = None
        if needs_research or not supplied:
            try:
                researched_areas, description, _ = await self.research_role(
                    company_name=company_name,
                    title=title,
                    known_topics=known_topics,
                )
            except Exception as exc:
                logger.info("resolve_role research skipped: %s", exc)

        # Prefer supplied (from search suggestion), then researched, then existing
        final_areas = list(dict.fromkeys(supplied + researched_areas))
        if not final_areas and row:
            final_areas = list(row.get("focus_areas") or [])
        if not final_areas:
            final_areas = ["arrays", "system-design", "behavioral"]
        # Ground with company interview topics
        for topic in known_topics:
            slug = str(topic).strip().lower().replace(" ", "-")
            if slug and slug not in final_areas and len(final_areas) < 8:
                final_areas.append(slug)
        final_areas = final_areas[:8]

        final_description = description or (row.get("description") if row else None)

        if row:
            updates: Dict[str, Any] = {}
            if final_areas != (row.get("focus_areas") or []):
                updates["focus_areas"] = final_areas
            if final_description and not row.get("description"):
                updates["description"] = final_description
            if level and row.get("level") != level:
                # Keep existing level unless caller explicitly set a different one
                updates["level"] = resolved_level
            if updates:
                updated = (
                    self.supabase.table("roles")
                    .update(updates)
                    .eq("id", str(row["id"]))
                    .execute()
                )
                if updated.data:
                    return Role(**updated.data[0])
            return Role(**row)

        # Try match without level constraint first
        by_title = (
            self.supabase.table("roles")
            .select("*")
            .eq("company_id", str(company_id))
            .ilike("title", title)
            .execute()
        )
        if by_title.data:
            return Role(**by_title.data[0])

        insert_row = {
            "company_id": str(company_id),
            "title": title,
            "level": resolved_level,
            "focus_areas": final_areas,
            "description": final_description,
        }
        created = self.supabase.table("roles").insert(insert_row).execute()
        if not created.data:
            refetch = (
                self.supabase.table("roles")
                .select("*")
                .eq("company_id", str(company_id))
                .ilike("title", title)
                .limit(1)
                .execute()
            )
            if refetch.data:
                return Role(**refetch.data[0])
            raise RuntimeError("Failed to save role")
        return Role(**created.data[0])

    # ------------------------------------------------------------------
    # Real-world question generation (internet-grounded, difficulty-aware)
    # ------------------------------------------------------------------
    def difficulties_for_experience(self, experience_level: Optional[str]) -> List[str]:
        return DIFFICULTY_BY_EXPERIENCE.get(experience_level or "fresher", ["easy", "medium", "hard"])

    async def ensure_plan_questions(
        self,
        company: Company,
        role: Role,
        experience_level: Optional[str],
        weekly_plan: List[Dict[str, Any]],
    ) -> int:
        """AI-driven: analyse company + role + difficulty and generate questions via LLM.

        Supabase is only a store for linking (module_questions FK). The source of
        truth for question content is the AI API, not a local or static bank.
        Returns number of questions inserted this call.
        """
        rows = await self.generate_questions_via_ai(
            company=company,
            role=role,
            experience_level=experience_level,
            weekly_plan=weekly_plan,
        )
        return len(rows)

    async def generate_questions_via_ai(
        self,
        company: Company,
        role: Role,
        experience_level: Optional[str],
        weekly_plan: List[Dict[str, Any]],
        force: bool = False,
    ) -> List[Dict[str, Any]]:
        """Ask the LLM to analyse company/role/difficulty and emit tailored questions.

        - AI is the only content source (no local bank).
        - Generated rows are persisted to Supabase with company_id + role_id so
          modules can link them; we return those persisted rows (with ids).
        - Skips generation when enough AI questions already exist for this
          company+role+topics unless force=True.
        """
        if not self.ai.available:
            logger.info("AI unavailable for question generation; using verified topic matches")
            return []

        difficulties = self.difficulties_for_experience(experience_level)
        topics: List[str] = []
        for week in weekly_plan:
            for topic in week.get("topics", []) or []:
                if topic and topic not in topics:
                    topics.append(topic)
        if not topics:
            topics = ["arrays", "system-design", "behavioral"]

        from app.services.topic_bank import normalize_topic, topic_aliases_for

        filter_topics: List[str] = []
        for t in topics:
            for name in {t, normalize_topic(t), *topic_aliases_for(t)}:
                if name and name not in filter_topics:
                    filter_topics.append(name)

        # Existing AI rows for this company+role (cache / dedupe)
        existing: List[Dict[str, Any]] = []
        try:
            scan = (
                self.supabase.table("questions")
                .select("*")
                .eq("verified", True)
                .eq("company_id", str(company.id))
                .eq("role_id", str(role.id))
                .in_("topic", filter_topics)
                .limit(500)
                .execute()
            )
            existing = list(scan.data or [])
        except Exception as exc:
            logger.debug("Existing AI question scan failed: %s", exc)

        def _covered(topic: str) -> int:
            allowed = {
                normalize_topic(topic) or topic,
                topic,
                *topic_aliases_for(topic),
            }
            n = 0
            for row in existing:
                q_raw = (row.get("topic") or "").strip().lower()
                q_topic = normalize_topic(row.get("topic") or "")
                if q_raw in allowed or q_topic in allowed:
                    n += 1
            return n

        missing = [t for t in topics if _covered(t) < 3]
        if not missing and existing and not force:
            logger.info(
                "AI questions already present for %s/%s (%s rows, topics covered)",
                company.name,
                role.title,
                len(existing),
            )
            return existing

        topics_to_gen = missing or topics

        # Optional web context (only if Tavily configured)
        snippets: List[Dict[str, str]] = []
        if self.settings.TAVILY_API_KEY:
            search_queries = [
                f"{company.name} {role.title} interview questions",
                f"{company.name} {role.title} difficulty hiring bar",
            ]
            for q in search_queries:
                snippets.extend(await self.web_search(q, max_results=4))
        web_context = "\n\n".join(
            f"[{s['title']}]({s['url']})\n{s['content'][:500]}" for s in snippets
        ) or "(no live web results — use your knowledge of this company's interview style)"

        difficulty_line = ", ".join(difficulties)
        experience_label = experience_level or "unknown"
        role_level = role.level or "unknown"
        known = ", ".join(company.known_topics or []) or "n/a"
        focus = ", ".join(role.focus_areas or []) or "n/a"

        existing_titles = {
            (r.get("title") or "").lower() for r in existing if r.get("title")
        }

        inserted_rows: List[Dict[str, Any]] = []
        # A dozen full questions won't fit a small Groq completion. Keep each
        # batch useful on its own if a later call exhausts the minute quota.
        small_budget = self.ai.groq_client and self.settings.GROQ_MAX_OUTPUT_TOKENS <= 1000
        batch_size = 2 if small_budget else 4
        per_topic = 1 if small_budget else 3
        for i in range(0, len(topics_to_gen), batch_size):
            batch = topics_to_gen[i : i + batch_size]
            prompt = f"""You are a senior technical interviewer designing practice questions.

Analyse this target and SELECT/CREATE questions that match it exactly:

Company: {company.name}
Company known interview topics: {known}
Role: {role.title}
Role level: {role_level}
Role focus areas: {focus}
Candidate experience level: {experience_label}
Required difficulty band (calibrated to experience): {difficulty_line}
Topics for this batch: {", ".join(batch)}

Live research context:
{web_context}

Rules:
- Ground every question in what {company.name} actually asks candidates for {role.title}.
- Match the difficulty band above (do not overshoot fresher candidates with hard system-design-only sets).
- Prefer the company's known topics and the role focus areas when they overlap this batch.
- Types: coding | system-design | behavioral | sql | mcq — pick what fits the topic.
- For MCQ use examples[0] = {{"options": [...], "answer": "A"|"B"|"C"|"D", "explanation": "..."}}.
- For coding include starter_code for python/javascript/java/cpp when useful.
- Skip titles that already exist: {sorted(existing_titles)[:15] or "(none)"}.

Return a compact JSON array of exactly {len(batch) * per_topic} questions ({per_topic} per topic). Each object:
{{
  "topic": "<must be one of this batch's topics>",
  "difficulty": "easy"|"medium"|"hard",
  "type": "coding"|"system-design"|"behavioral"|"sql"|"mcq",
  "title": "concise unique title",
  "description": "full question statement",
  "constraints": "string or null",
  "examples": [{{"input": ..., "output": ..., "explanation": "..."}}],
  "starter_code": {{"python": "...", "javascript": "..."}},
  "solution": "reference solution or model answer",
  "explanation": "1-2 sentence approach",
  "time_limit_minutes": 15-60,
  "tags": ["2-4", "lowercase", "tags"]
}}
Return JSON only."""

            try:
                data = self._parse_json(await self.ai._call_llm(prompt, 0.55, json_mode=True))
                items = data if isinstance(data, list) else (data or {}).get("questions", [])
            except Exception as exc:
                logger.warning("AI question batch failed for %s: %s", batch, exc)
                break

            cleaned: List[Dict[str, Any]] = []
            for item in items:
                if not isinstance(item, dict):
                    continue
                topic = str(item.get("topic") or "").strip().lower()
                if topic not in {t.lower() for t in batch} | {
                    normalize_topic(t) for t in batch
                }:
                    # allow alias match into batch
                    if normalize_topic(topic) not in {
                        normalize_topic(t) for t in batch
                    }:
                        continue
                difficulty = str(item.get("difficulty") or "").lower()
                if difficulty not in ("easy", "medium", "hard"):
                    difficulty = difficulties[0] if difficulties else "medium"
                # Prefer difficulty in the experience band when possible
                if difficulty not in difficulties and difficulties:
                    difficulty = difficulties[len(cleaned) % len(difficulties)]
                qtype = str(item.get("type") or "coding").lower()
                if qtype not in ("coding", "system-design", "behavioral", "sql", "mcq"):
                    qtype = "coding"
                title = str(item.get("title") or "").strip()
                description = str(item.get("description") or "").strip()
                if not title or not description:
                    continue
                if title.lower() in existing_titles:
                    continue
                existing_titles.add(title.lower())
                cleaned.append(
                    {
                        "topic": topic,
                        "difficulty": difficulty,
                        "type": qtype,
                        "title": title,
                        "description": description,
                        "constraints": item.get("constraints"),
                        "examples": item.get("examples")
                        if isinstance(item.get("examples"), list)
                        else [],
                        "starter_code": item.get("starter_code")
                        if isinstance(item.get("starter_code"), dict)
                        else {},
                        "solution": item.get("solution"),
                        "explanation": item.get("explanation"),
                        "time_limit_minutes": int(item.get("time_limit_minutes") or 30),
                        "tags": [
                            str(t).lower()
                            for t in (item.get("tags") or [])
                            if str(t).strip()
                        ][:4],
                        "source": "ai-generated",
                        "verified": True,
                        "company_id": str(company.id),
                        "role_id": str(role.id),
                    }
                )

            if not cleaned:
                continue

            # Persist to Supabase (store for linking only — content came from AI)
            try:
                created = (
                    self.supabase.table("questions").insert(cleaned).execute()
                )
                for row in created.data or cleaned:
                    if row.get("id"):
                        inserted_rows.append(row)
            except Exception as exc:
                logger.warning("Failed to persist AI questions: %s", exc)
                for row in cleaned:
                    try:
                        one = (
                            self.supabase.table("questions").insert(row).execute()
                        )
                        if one.data and one.data[0].get("id"):
                            inserted_rows.append(one.data[0])
                    except Exception as inner:
                        logger.debug("Single AI question insert failed: %s", inner)

        if inserted_rows:
            logger.info(
                "AI generated %s questions for %s/%s (experience=%s, band=%s, topics=%s)",
                len(inserted_rows),
                company.name,
                role.title,
                experience_label,
                difficulty_line,
                topics_to_gen,
            )
        elif not existing:
            logger.warning(
                "AI returned no usable questions for %s/%s topics=%s",
                company.name,
                role.title,
                topics_to_gen,
            )

        # Return full set for this company+role (existing + new)
        if inserted_rows or existing:
            try:
                scan = (
                    self.supabase.table("questions")
                    .select("*")
                    .eq("verified", True)
                    .eq("company_id", str(company.id))
                    .eq("role_id", str(role.id))
                    .in_("topic", filter_topics)
                    .limit(500)
                    .execute()
                )
                return list(scan.data or [])
            except Exception:
                return existing + inserted_rows
        return inserted_rows

    def _recent_company_questions(
        self,
        company_id: UUID,
        role_id: Optional[UUID],
        difficulties: List[str],
    ) -> List[dict]:
        cutoff = (
            datetime.now(timezone.utc) - timedelta(days=QUESTION_CACHE_DAYS)
        ).isoformat()
        query = (
            self.supabase.table("questions")
            .select("*")
            .eq("company_id", str(company_id))
            .eq("verified", True)
            .eq("source", "ai-generated")
            .gte("updated_at", cutoff)
            .limit(200)
        )
        if role_id:
            # Prefer role-specific, but accept company-wide too
            result = query.execute()
            rows = result.data or []
            role_rows = [r for r in rows if r.get("role_id") == str(role_id)]
            company_rows = [r for r in rows if not r.get("role_id")]
            preferred = role_rows + company_rows
        else:
            preferred = (query.execute().data or [])

        return [r for r in preferred if r.get("difficulty") in difficulties] or preferred

    async def _generate_question_batch(
        self,
        company: Company,
        role: Role,
        topics: List[str],
        difficulties: List[str],
        web_context: str,
        existing_titles: set,
    ) -> List[Dict[str, Any]]:
        if not self.ai.available:
            return []
        difficulty_line = ", ".join(difficulties)
        prompt = f"""Generate real-world interview practice questions for a candidate preparing for {role.title} at {company.name}.

User experience/difficulty band: {difficulty_line}
Topics for this batch: {", ".join(topics)}

Live web research about their interviews:
{web_context}

Return a JSON array of exactly {len(topics) * 3} questions (about 3 per topic).
Each object must have:
- topic: one of the batch topics
- difficulty: easy | medium | hard (match the difficulty band above)
- type: coding | system-design | behavioral | sql | mcq (pick what fits)
- title: concise unique title
- description: full question statement (for coding include input/output description)
- constraints: short string or null
- examples: array of {{input, output, explanation}} (1-2 items)
- starter_code: object language->code for python, javascript, java, cpp (coding types; else {{}})
- solution: reference solution (pseudocode ok for system-design/behavioral)
- explanation: 1-2 sentence approach explanation
- time_limit_minutes: number 15-60
- tags: 2-4 lowercase tags

Ground questions in what {company.name} is known to ask. Skip titles that already exist: {sorted(existing_titles)[:20] or "(none)"}.
Return JSON only."""

        try:
            data = self._parse_json(await self.ai._call_llm(prompt, 0.55, json_mode=True))
            items = data if isinstance(data, list) else data.get("questions", [])
            cleaned: List[Dict[str, Any]] = []
            for item in items:
                if not isinstance(item, dict):
                    continue
                topic = str(item.get("topic") or "").strip().lower()
                if topic not in topics:
                    continue
                difficulty = str(item.get("difficulty") or "medium").lower()
                if difficulty not in ("easy", "medium", "hard"):
                    difficulty = difficulties[0] if difficulties else "medium"
                qtype = str(item.get("type") or "coding").lower()
                if qtype not in ("coding", "system-design", "behavioral", "sql", "mcq"):
                    qtype = "coding"
                title = str(item.get("title") or "").strip()
                description = str(item.get("description") or "").strip()
                if not title or not description:
                    continue
                if title.lower() in existing_titles:
                    continue
                cleaned.append(
                    {
                        "topic": topic,
                        "difficulty": difficulty,
                        "type": qtype,
                        "title": title,
                        "description": description,
                        "constraints": item.get("constraints"),
                        "examples": item.get("examples")
                        if isinstance(item.get("examples"), list)
                        else [],
                        "starter_code": item.get("starter_code")
                        if isinstance(item.get("starter_code"), dict)
                        else {},
                        "solution": item.get("solution"),
                        "explanation": item.get("explanation"),
                        "time_limit_minutes": int(item.get("time_limit_minutes") or 30),
                        "tags": [
                            str(t).lower()
                            for t in (item.get("tags") or [])
                            if str(t).strip()
                        ][:4],
                    }
                )
                existing_titles.add(title.lower())
            return cleaned
        except Exception as exc:
            logger.warning("Question batch generation failed: %s", exc)
            return []

    async def _insert_question_if_new(
        self,
        company: Company,
        role: Role,
        item: Dict[str, Any],
    ) -> bool:
        # Dedupe by title globally (any company) before insert
        existing = (
            self.supabase.table("questions")
            .select("id")
            .ilike("title", item["title"])
            .limit(1)
            .execute()
        )
        if existing.data:
            return False

        row = {
            "company_id": str(company.id),
            "role_id": str(role.id),
            "topic": item["topic"],
            "subtopic": None,
            "difficulty": item["difficulty"],
            "type": item["type"],
            "title": item["title"],
            "description": item["description"],
            "constraints": item.get("constraints"),
            "examples": item.get("examples") or [],
            "starter_code": item.get("starter_code") or {},
            "solution": item.get("solution"),
            "explanation": item.get("explanation"),
            "time_limit_minutes": item.get("time_limit_minutes") or 30,
            "tags": item.get("tags") or [],
            "source": "ai-generated",
            "verified": True,
        }
        try:
            created = self.supabase.table("questions").insert(row).execute()
            return bool(created.data)
        except Exception as exc:
            logger.warning("Failed to insert generated question: %s", exc)
            return False

    @staticmethod
    def _parse_json(text: str) -> Any:
        from app.services.ai_service import _extract_json

        return _extract_json(text)


_research_service: Optional[ResearchService] = None


def get_research_service() -> ResearchService:
    global _research_service
    if _research_service is None:
        _research_service = ResearchService()
    return _research_service
