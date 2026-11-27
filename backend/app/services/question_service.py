"""Question bank and code execution service."""
import json
import logging
import os
import shutil
import subprocess
import sys
import tempfile
import time
from typing import Any, Dict, List, Optional
from uuid import UUID

from app.core.config import get_settings
from app.db.supabase import get_supabase_admin
from app.models.ai import QuestionGenerationRequest
from app.models.question import Question, QuestionCreate, QuestionResponse
from app.services.ai_service import get_ai_service

logger = logging.getLogger(__name__)

LANGUAGE_CONFIGS = {
    "python": {
        "file": "solution.py",
        "docker_image": "python:3.11-slim",
        "docker_cmd": ["python", "solution.py"],
        "local_cmd": None,  # resolved at runtime to sys.executable
    },
    "javascript": {
        "file": "solution.js",
        "docker_image": "node:20-slim",
        "docker_cmd": ["node", "solution.js"],
        "local_cmd": ["node", "solution.js"],
    },
    "java": {
        "file": "Solution.java",
        "docker_image": "openjdk:21-slim",
        "docker_cmd": ["sh", "-c", "javac Solution.java && java Solution"],
        "local_cmd": ["sh", "-c", "javac Solution.java && java Solution"],
    },
    "cpp": {
        "file": "solution.cpp",
        "docker_image": "gcc:latest",
        "docker_cmd": ["sh", "-c", "g++ solution.cpp -o solution && ./solution"],
        "local_cmd": ["sh", "-c", "g++ solution.cpp -o solution && ./solution"],
    },
}


class QuestionService:
    def __init__(self):
        self.supabase = get_supabase_admin()
        self.settings = get_settings()

    # ------------------------------------------------------------------
    # CRUD
    # ------------------------------------------------------------------
    async def create_question(self, question: QuestionCreate) -> Question:
        result = (
            self.supabase.table("questions")
            .insert(question.model_dump(mode="json"))
            .execute()
        )
        if result.data:
            return Question(**result.data[0])
        raise RuntimeError("Failed to create question")

    async def get_question(self, question_id: UUID) -> Optional[Question]:
        result = (
            self.supabase.table("questions")
            .select("*")
            .eq("id", str(question_id))
            .execute()
        )
        return Question(**result.data[0]) if result.data else None

    async def list_questions(
        self,
        company_id: Optional[UUID] = None,
        role_id: Optional[UUID] = None,
        topic: Optional[str] = None,
        difficulty: Optional[str] = None,
        type: Optional[str] = None,
        verified_only: bool = True,
        limit: int = 50,
        offset: int = 0,
    ) -> List[Question]:
        query = self.supabase.table("questions").select("*")
        if verified_only:
            query = query.eq("verified", True)
        if company_id:
            query = query.eq("company_id", str(company_id))
        if role_id:
            query = query.eq("role_id", str(role_id))
        if topic:
            query = query.eq("topic", topic)
        if difficulty:
            query = query.eq("difficulty", difficulty)
        if type:
            query = query.eq("type", type)

        result = query.order("created_at", desc=True).range(offset, offset + limit - 1).execute()
        return [Question(**q) for q in result.data]

    async def update_question(
        self, question_id: UUID, updates: Dict[str, Any]
    ) -> Optional[Question]:
        result = (
            self.supabase.table("questions")
            .update(updates)
            .eq("id", str(question_id))
            .execute()
        )
        return Question(**result.data[0]) if result.data else None

    async def delete_question(self, question_id: UUID) -> bool:
        result = (
            self.supabase.table("questions")
            .delete()
            .eq("id", str(question_id))
            .execute()
        )
        return bool(result.data)

    async def get_topics(self, company_id: Optional[UUID] = None) -> List[str]:
        query = self.supabase.table("questions").select("topic").eq("verified", True)
        if company_id:
            query = query.eq("company_id", str(company_id))
        result = query.execute()
        return sorted({q["topic"] for q in result.data if q.get("topic")})

    async def get_solution(self, question_id: UUID) -> Optional[Dict[str, Any]]:
        question = await self.get_question(question_id)
        if not question:
            return None
        return {
            "solution": question.solution,
            "explanation": question.explanation,
            "starter_code": question.starter_code,
        }

    # ------------------------------------------------------------------
    # Submission / feedback
    # ------------------------------------------------------------------
    async def submit_solution(
        self, question_id: UUID, code: str, language: str
    ) -> QuestionResponse:
        question = await self.get_question(question_id)
        if not question:
            raise ValueError("Question not found")

        test_results = await self.run_tests(question, code, language)
        passed_count = sum(1 for r in test_results if r.get("passed"))
        total_count = len(test_results)
        passed = total_count > 0 and passed_count == total_count

        feedback = await self.generate_feedback(
            question_id, code, language, test_results, passed
        )

        return QuestionResponse(
            passed=passed,
            passed_testcases=passed_count,
            total_testcases=total_count,
            test_results=test_results,
            execution_time_ms=sum(r.get("execution_time_ms", 0) for r in test_results),
            memory_used_mb=max((r.get("memory_used_mb", 0) for r in test_results), default=0),
            ai_feedback=feedback,
        )

    async def generate_feedback(
        self,
        question_id: UUID,
        code: str,
        language: str,
        test_results: List[Dict[str, Any]],
        passed: bool,
    ) -> str:
        from app.models.ai import CodeFeedbackRequest

        request = CodeFeedbackRequest(
            question_id=question_id,
            user_code=code,
            language=language,
            test_results=test_results,
            passed=passed,
        )
        try:
            feedback = await get_ai_service().generate_code_feedback(request)
            return feedback.model_dump_json()
        except Exception as exc:  # AI feedback is optional
            logger.info("AI feedback unavailable: %s", exc)
            return json.dumps(
                {
                    "correctness": "correct" if passed else "incorrect",
                    "suggestions": [
                        "All tests passed." if passed else "Review the failing test cases."
                    ],
                    "edge_cases_missed": [],
                }
            )

    async def generate_questions(self, request: QuestionGenerationRequest) -> List[Question]:
        generated = await get_ai_service().generate_questions(request)
        created: List[Question] = []
        for data in generated:
            data.update(
                {
                    "company_id": str(request.company_id) if request.company_id else None,
                    "role_id": str(request.role_id) if request.role_id else None,
                    "topic": request.topic,
                    "subtopic": request.subtopic,
                    "difficulty": request.difficulty,
                    "type": request.type,
                    "source": "ai-generated",
                    "verified": False,
                }
            )
            created.append(await self.create_question(QuestionCreate(**data)))
        return created

    # ------------------------------------------------------------------
    # Code execution
    # ------------------------------------------------------------------
    async def run_tests(
        self, question: Question, code: str, language: str
    ) -> List[Dict[str, Any]]:
        """Run code against examples, or self-check non-coding question types."""
        qtype = (question.type or "coding").lower()
        if qtype in ("mcq", "behavioral", "system-design"):
            return self._self_check_question(question, code)

        test_cases = question.examples or []
        if not test_cases:
            # Non-runnable coding stub: treat as self-review, not a hard fail
            if not (question.starter_code or {}):
                return [
                    {
                        "test_case": 1,
                        "input": None,
                        "expected": None,
                        "actual": "",
                        "passed": True,
                        "error": None,
                        "execution_time_ms": 0,
                        "memory_used_mb": 0,
                        "note": "No automated tests — self-review against the solution.",
                    }
                ]
            return [
                {
                    "test_case": 1,
                    "input": None,
                    "expected": None,
                    "actual": "",
                    "passed": False,
                    "error": "This question has no runnable test cases.",
                    "execution_time_ms": 0,
                    "memory_used_mb": 0,
                }
            ]

        # MCQ examples may be stored as options/answer rather than input/output
        if any("options" in (t or {}) and "answer" in (t or {}) for t in test_cases):
            return self._grade_mcq(question, code)

        results: List[Dict[str, Any]] = []
        for index, test_case in enumerate(test_cases):
            input_data = test_case.get("input", "")
            expected = test_case.get("output", "")
            # Always serialize to JSON so strings, numbers, arrays and objects
            # all follow the same stdin contract as the starter templates.
            stdin_data = json.dumps(input_data)

            started = time.perf_counter()
            try:
                stdout, stderr, exit_code, engine = self._execute(
                    code, language, stdin_data
                )
                elapsed_ms = int((time.perf_counter() - started) * 1000)
                passed = exit_code == 0 and self._outputs_match(stdout, expected)
                error = None
                if not passed:
                    if exit_code != 0:
                        error = (stderr or stdout or "Execution failed").strip()[:2000]
                    elif stderr and stderr.strip():
                        error = stderr.strip()[:2000]
                results.append(
                    {
                        "test_case": index + 1,
                        "input": input_data,
                        "expected": expected,
                        "actual": stdout.strip()[:5000],
                        "passed": passed,
                        "error": error,
                        "execution_time_ms": elapsed_ms,
                        "memory_used_mb": 0,
                        "engine": engine,
                    }
                )
            except Exception as exc:
                elapsed_ms = int((time.perf_counter() - started) * 1000)
                results.append(
                    {
                        "test_case": index + 1,
                        "input": input_data,
                        "expected": expected,
                        "actual": "",
                        "passed": False,
                        "error": str(exc)[:2000],
                        "execution_time_ms": elapsed_ms,
                        "memory_used_mb": 0,
                    }
                )
        return results

    def _grade_mcq(self, question: Question, answer: str) -> List[Dict[str, Any]]:
        """Grade an MCQ answer (letter A-D or option text)."""
        results: List[Dict[str, Any]] = []
        selected = (answer or "").strip()
        for index, test_case in enumerate(question.examples or []):
            expected = str(test_case.get("answer") or "").strip()
            options = test_case.get("options") or []
            explanation = test_case.get("explanation")
            passed = False
            if selected:
                # Accept letter or full option text
                if selected.upper() == expected.upper():
                    passed = True
                else:
                    # Map letter → option text
                    letter_index = ord(expected.upper()) - ord("A") if expected else -1
                    if 0 <= letter_index < len(options):
                        passed = selected.strip().lower() == str(
                            options[letter_index]
                        ).strip().lower()
                    else:
                        passed = selected.strip().lower() == expected.strip().lower()
            results.append(
                {
                    "test_case": index + 1,
                    "input": options,
                    "expected": expected,
                    "actual": selected,
                    "passed": passed,
                    "error": None
                    if passed
                    else (explanation or "Incorrect answer. Review the explanation."),
                    "execution_time_ms": 0,
                    "memory_used_mb": 0,
                }
            )
        return results or [
            {
                "test_case": 1,
                "input": None,
                "expected": None,
                "actual": selected,
                "passed": bool(selected),
                "error": None if selected else "Select an answer.",
                "execution_time_ms": 0,
                "memory_used_mb": 0,
            }
        ]

    def _self_check_question(self, question: Question, answer: str) -> List[Dict[str, Any]]:
        """Pass when the learner submitted a non-empty answer (MCQ/essay/design)."""
        text = (answer or "").strip()
        if not text:
            return [
                {
                    "test_case": 1,
                    "input": None,
                    "expected": "non-empty answer",
                    "actual": "",
                    "passed": False,
                    "error": "Submit your answer before checking.",
                    "execution_time_ms": 0,
                    "memory_used_mb": 0,
                }
            ]
        # MCQ: try structured grading first
        if question.type == "mcq" and question.examples:
            if any("options" in (t or {}) for t in question.examples):
                return self._grade_mcq(question, text)
        return [
            {
                "test_case": 1,
                "input": None,
                "expected": "non-empty answer",
                "actual": text[:500],
                "passed": True,
                "error": None,
                "execution_time_ms": 0,
                "memory_used_mb": 0,
                "note": "Answer recorded. Compare with the model solution.",
            }
        ]

    @staticmethod
    def _outputs_match(stdout: str, expected: Any) -> bool:
        actual = (stdout or "").strip()
        if isinstance(expected, str):
            expected_text = expected.strip()
            try:
                parsed = json.loads(actual)
            except (ValueError, TypeError):
                return actual == expected_text
            return parsed == expected_text if not isinstance(parsed, str) else parsed == expected_text

        try:
            return json.loads(actual) == expected
        except (ValueError, TypeError):
            return False

    def _execute(
        self, code: str, language: str, stdin_data: str
    ) -> tuple[str, str, int, str]:
        """Execute code via Docker when possible, otherwise locally."""
        config = LANGUAGE_CONFIGS.get(language)
        if not config:
            raise ValueError(f"Unsupported language: {language}")

        timeout = self.settings.CODE_EXECUTION_TIMEOUT

        if self.settings.DOCKER_ENABLED and self._docker_available():
            try:
                return self._execute_docker(code, config, stdin_data, timeout)
            except Exception as exc:
                logger.warning("Docker execution failed, falling back: %s", exc)

        if self.settings.LOCAL_CODE_EXECUTION_FALLBACK:
            return self._execute_local(code, language, config, stdin_data, timeout)

        raise RuntimeError(
            "Code execution is unavailable. Start Docker or enable local fallback."
        )

    def _execute_docker(
        self,
        code: str,
        config: Dict[str, Any],
        stdin_data: str,
        timeout: int,
    ) -> tuple[str, str, int, str]:
        import docker

        client = docker.from_env()
        with tempfile.TemporaryDirectory() as tmpdir:
            filepath = os.path.join(tmpdir, config["file"])
            with open(filepath, "w", encoding="utf-8") as handle:
                handle.write(code)

            container = client.containers.run(
                config["docker_image"],
                command=config["docker_cmd"],
                volumes={tmpdir: {"bind": "/app", "mode": "rw"}},
                working_dir="/app",
                stdin_open=True,
                detach=True,
                mem_limit="256m",
                cpu_quota=50000,
                network_disabled=True,
            )
            try:
                sock = container.attach_socket(params={"stdin": 1, "stream": 1})
                sock._sock.sendall(stdin_data.encode("utf-8"))
                sock._sock.shutdown(1)
                sock.close()
                wait_result = container.wait(timeout=timeout)
                exit_code = int(wait_result.get("StatusCode", 1))
                stdout = container.logs(stdout=True, stderr=False).decode(
                    "utf-8", errors="replace"
                )
                stderr = container.logs(stdout=False, stderr=True).decode(
                    "utf-8", errors="replace"
                )
            finally:
                container.remove(force=True)

        return stdout, stderr, exit_code, "docker"

    def _execute_local(
        self,
        code: str,
        language: str,
        config: Dict[str, Any],
        stdin_data: str,
        timeout: int,
    ) -> tuple[str, str, int, str]:
        if language == "python":
            command = [sys.executable, config["file"]]
        else:
            command = config["local_cmd"]
            if not command:
                raise RuntimeError(f"Local execution is not supported for {language}")
            if not shutil.which(command[0]) and command[0] != "sh":
                raise RuntimeError(
                    f"{command[0]} is not installed. Install it or start Docker."
                )

        with tempfile.TemporaryDirectory() as tmpdir:
            filepath = os.path.join(tmpdir, config["file"])
            with open(filepath, "w", encoding="utf-8") as handle:
                handle.write(code)

            env = {
                "PATH": os.environ.get("PATH", ""),
                "HOME": tmpdir,
                "LANG": "C.UTF-8",
                "PYTHONIOENCODING": "utf-8",
            }
            completed = subprocess.run(
                command,
                cwd=tmpdir,
                input=stdin_data,
                capture_output=True,
                text=True,
                timeout=timeout,
                env=env,
            )
        return completed.stdout, completed.stderr, completed.returncode, "local"

    _docker_checked = False
    _docker_ok = False

    def _docker_available(self) -> bool:
        if QuestionService._docker_checked:
            return QuestionService._docker_ok
        QuestionService._docker_checked = True
        try:
            import docker

            docker.from_env().ping()
            QuestionService._docker_ok = True
        except Exception:
            QuestionService._docker_ok = False
        return QuestionService._docker_ok

    # Backwards-compatible alias
    async def _run_tests(
        self, question: Question, code: str, language: str
    ) -> List[Dict[str, Any]]:
        return await self.run_tests(question, code, language)


_question_service: Optional[QuestionService] = None


def get_question_service() -> QuestionService:
    global _question_service
    if _question_service is None:
        _question_service = QuestionService()
    return _question_service
