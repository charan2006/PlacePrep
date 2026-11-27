"""Admin workspace authorization and management behavior. No network calls."""
import os
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import AsyncMock, Mock, patch
from uuid import UUID, uuid4

from fastapi import FastAPI
from fastapi.routing import APIRoute
from fastapi.testclient import TestClient

from app.api.deps import require_admin
from app.api.routes.admin import router as admin_router
from app.core.config import Settings
from app.models.prep_program import PrepProgram
from app.models.progress import ProgressSummary

ADMIN_ID = UUID("00000000-0000-4000-8000-000000000001")
OTHER_ADMIN_ID = UUID("00000000-0000-4000-8000-000000000003")
LEARNER_ID = UUID("00000000-0000-4000-8000-000000000002")
STRANGER_ID = UUID("00000000-0000-4000-8000-000000000004")
TOKENS = {str(ADMIN_ID), str(OTHER_ADMIN_ID), str(LEARNER_ID), str(STRANGER_ID)}

ADMIN_ROUTES = [
    ("GET", "/api/admin/users"),
    ("POST", "/api/admin/users"),
    ("GET", "/api/admin/users/{id}"),
    ("POST", "/api/admin/users/{id}/programs"),
    ("DELETE", "/api/admin/users/{id}"),
]

VALID_BODIES = {
    ("POST", "/api/admin/users"): {
        "email": "new.learner@example.com",
        "password": "initial-pass-1",
        "full_name": "New Learner",
    },
    ("POST", "/api/admin/users/{id}/programs"): {
        "company_id": str(uuid4()),
        "role_id": str(uuid4()),
        "total_weeks": 6,
    },
}


def settings(**overrides) -> Settings:
    with patch.dict(os.environ, {}, clear=True):
        return Settings(
            _env_file=None,
            SUPABASE_URL="http://localhost",
            SUPABASE_ANON_KEY="test",
            SUPABASE_SERVICE_ROLE_KEY="test",
            DATABASE_URL="postgresql://localhost/test",
            **{"ADMIN_USER_IDS": {ADMIN_ID, OTHER_ADMIN_ID}, **overrides},
        )


def table_result(data):
    """Chain mock for `table(...).select(...).eq(...).in_(...).execute()`."""
    chain = Mock()
    chain.select.return_value = chain
    chain.eq.return_value = chain
    chain.in_.return_value = chain
    chain.execute.return_value = SimpleNamespace(data=data)
    return chain


def walk_routes(routes):
    """Yield APIRoutes, descending into routers FastAPI wraps on include."""
    for route in routes:
        if isinstance(route, APIRoute):
            yield route
        included = getattr(route, "original_router", None)
        if included is not None:
            yield from walk_routes(included.routes)


def supabase_user(uid: UUID, email: str) -> SimpleNamespace:
    return SimpleNamespace(
        id=str(uid),
        email=email,
        created_at=datetime(2024, 1, 1, tzinfo=timezone.utc),
        user_metadata={},
    )


def progress_summary() -> ProgressSummary:
    return ProgressSummary(
        total_questions_attempted=10,
        total_questions_solved=7,
        overall_mastery="strong",
        topics=[{"topic": "arrays", "questions_attempted": 5, "questions_solved": 5}],
        weekly_activity=[],
        streak_days=3,
        max_streak_days=9,
    )


class AdminAuthorizationTests(TestCase):
    """The allowlist is enforced by the server, independent of the UI."""

    def setUp(self):
        self.cfg = settings()
        self.app = FastAPI()
        self.app.include_router(admin_router, prefix="/api")

        # Bearer token -> user id, without contacting Supabase.
        self.auth = Mock()

        def get_user(token):
            if token in TOKENS:
                return SimpleNamespace(user=SimpleNamespace(id=token))
            raise ValueError("invalid token")

        self.auth.auth.get_user.side_effect = get_user

        self.admin_client = Mock()
        self.admin_client.table.side_effect = lambda name: table_result(
            {
                "profiles": [
                    {"id": str(ADMIN_ID), "full_name": "Admin"},
                    {"id": str(LEARNER_ID), "full_name": "Learner"},
                ]
            }.get(name, [])
        )
        self.admin_client.auth.admin.list_users.return_value = [
            supabase_user(ADMIN_ID, "admin@example.com"),
            supabase_user(LEARNER_ID, "learner@example.com"),
        ]

        self._stop_patches = []
        for target in (
            "app.api.deps.get_settings",
            "app.api.routes.admin.get_settings",
            "app.api.routes.auth.get_settings",
        ):
            p = patch(target, return_value=self.cfg)
            p.start()
            self._stop_patches.append(p)
        self.auth_patch = patch("app.api.deps.get_supabase", return_value=self.auth)
        self.auth_patch.start()
        self._stop_patches.append(self.auth_patch)
        self.admin_patch = patch(
            "app.api.routes.admin.get_supabase_admin", return_value=self.admin_client
        )
        self.admin_patch.start()
        self._stop_patches.append(self.admin_patch)

        for p in self._stop_patches:
            self.addCleanup(p.stop)

        self.client = TestClient(self.app)

    @staticmethod
    def auth_headers(uid: UUID) -> dict:
        return {"Authorization": f"Bearer {uid}"}

    def request(self, method, path, uid=None, body=None, admin_client=None):
        client = admin_client or self.client
        return client.request(
            method,
            path.format(id=LEARNER_ID),
            json=VALID_BODIES.get((method, path)) if body is None else body,
            headers=self.auth_headers(uid) if uid else {},
        )

    # --- structural guarantee -------------------------------------------------

    def test_every_admin_route_is_wired_to_require_admin(self):
        routes = [
            route
            for route in walk_routes(self.app.routes)
            if route.path.startswith("/admin")
        ]
        self.assertEqual(len(routes), len(ADMIN_ROUTES))
        for route in routes:
            dependencies = [dependency.dependency for dependency in route.dependencies]
            self.assertIn(
                require_admin,
                dependencies,
                f"{route.path} is missing the require_admin dependency",
            )

    # --- anonymous and unauthorized callers -----------------------------------

    def test_anonymous_requests_are_unauthorized_and_never_reach_supabase(self):
        for method, path in ADMIN_ROUTES:
            with self.subTest(route=f"{method} {path}"):
                response = self.request(method, path)
                self.assertEqual(response.status_code, 401)
        self.admin_client.auth.admin.list_users.assert_not_called()

    def test_authenticated_non_admin_is_forbidden_on_every_route(self):
        for method, path in ADMIN_ROUTES:
            with self.subTest(route=f"{method} {path}"):
                response = self.request(method, path, uid=STRANGER_ID)
                self.assertEqual(response.status_code, 403)
                self.assertEqual(response.json()["detail"], "Administrator access required")
        self.admin_client.auth.admin.list_users.assert_not_called()
        self.admin_client.auth.admin.delete_user.assert_not_called()
        self.admin_client.auth.admin.create_user.assert_not_called()

    def test_invalid_token_is_unauthorized(self):
        response = self.client.get(
            "/api/admin/users", headers={"Authorization": "Bearer not-a-real-token"}
        )
        self.assertEqual(response.status_code, 401)

    def test_default_allowlist_grants_no_access(self):
        """An unset ADMIN_USER_IDS must not open the workspace."""
        with patch("app.api.deps.get_settings", return_value=settings(ADMIN_USER_IDS=set())):
            response = self.client.get(
                "/api/admin/users", headers=self.auth_headers(ADMIN_ID)
            )
        self.assertEqual(response.status_code, 403)

    # --- directory ------------------------------------------------------------

    def test_admin_can_list_the_directory(self):
        response = self.request("GET", "/api/admin/users", uid=ADMIN_ID)
        self.assertEqual(response.status_code, 200)
        users = response.json()
        self.assertEqual(len(users), 2)
        by_id = {user["id"]: user for user in users}
        self.assertTrue(by_id[str(ADMIN_ID)]["is_admin"])
        self.assertFalse(by_id[str(LEARNER_ID)]["is_admin"])
        self.assertEqual(by_id[str(LEARNER_ID)]["full_name"], "Learner")
        for user in users:
            self.assertNotIn("password", user)

    def test_directory_paging_is_forwarded(self):
        response = self.client.get(
            "/api/admin/users",
            params={"page": 3, "per_page": 50},
            headers=self.auth_headers(ADMIN_ID),
        )
        self.assertEqual(response.status_code, 200)
        self.admin_client.auth.admin.list_users.assert_called_once_with(
            page=3, per_page=50
        )

    # --- account creation -----------------------------------------------------

    def test_admin_can_add_a_user(self):
        created = supabase_user(LEARNER_ID, "new.learner@example.com")
        self.admin_client.auth.admin.create_user.return_value = SimpleNamespace(user=created)
        response = self.request("POST", "/api/admin/users", uid=ADMIN_ID)
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["email"], "new.learner@example.com")
        payload = self.admin_client.auth.admin.create_user.call_args.args[0]
        self.assertEqual(payload["password"], "initial-pass-1")
        self.assertTrue(payload["email_confirm"])

    def test_short_password_is_rejected(self):
        response = self.request(
            "POST",
            "/api/admin/users",
            uid=ADMIN_ID,
            body={"email": "a@example.com", "password": "short", "full_name": "A"},
        )
        self.assertEqual(response.status_code, 422)
        self.admin_client.auth.admin.create_user.assert_not_called()

    def test_invalid_email_is_rejected(self):
        response = self.request(
            "POST",
            "/api/admin/users",
            uid=ADMIN_ID,
            body={"email": "not-an-email", "password": "long-enough-pass", "full_name": "A"},
        )
        self.assertEqual(response.status_code, 422)

    def test_duplicate_account_returns_a_safe_message(self):
        conflict = Exception("duplicate")
        conflict.code = "email_exists"  # type: ignore[attr-defined]
        self.admin_client.auth.admin.create_user.side_effect = conflict
        response = self.request("POST", "/api/admin/users", uid=ADMIN_ID)
        self.assertEqual(response.status_code, 422)
        self.assertNotIn("duplicate", response.text)

    def test_unexpected_creation_failure_returns_502(self):
        self.admin_client.auth.admin.create_user.side_effect = RuntimeError("boom")
        response = self.request("POST", "/api/admin/users", uid=ADMIN_ID)
        self.assertEqual(response.status_code, 502)
        self.assertNotIn("boom", response.text)

    # --- learner report -------------------------------------------------------

    def test_admin_can_read_a_learner_report(self):
        progress = Mock()
        progress.get_progress_summary = AsyncMock(return_value=progress_summary())
        prep = Mock()
        prep.list_programs = AsyncMock(return_value=[])
        with patch(
            "app.api.routes.admin.get_progress_service", return_value=progress
        ), patch("app.api.routes.admin.get_prep_service", return_value=prep):
            response = self.request("GET", "/api/admin/users/{id}", uid=ADMIN_ID)

        self.assertEqual(response.status_code, 200)
        report = response.json()
        self.assertEqual(report["progress"]["total_questions_solved"], 7)
        self.assertEqual(report["programs"], [])
        progress.get_progress_summary.assert_awaited_once_with(LEARNER_ID)
        prep.list_programs.assert_awaited_once_with(LEARNER_ID)

    def test_unknown_profile_returns_404(self):
        self.admin_client.table.side_effect = lambda name: table_result(
            {"profiles": []}.get(name, [])
        )
        response = self.request("GET", "/api/admin/users/{id}", uid=ADMIN_ID)
        self.assertEqual(response.status_code, 404)

    # --- program generation ---------------------------------------------------

    def test_admin_can_generate_a_program_for_a_learner(self):
        program = PrepProgram(
            id=uuid4(),
            user_id=LEARNER_ID,
            status="active",
            current_week=1,
            created_at=datetime(2024, 1, 1, tzinfo=timezone.utc),
            updated_at=datetime(2024, 1, 1, tzinfo=timezone.utc),
            total_weeks=6,
        )
        with patch(
            "app.api.routes.admin.generate_for_user", new=AsyncMock(return_value=program)
        ) as generate:
            response = self.request(
                "POST", "/api/admin/users/{id}/programs", uid=ADMIN_ID
            )

        self.assertEqual(response.status_code, 201)
        generate.assert_awaited_once()
        passed_user, passed_program = generate.await_args.args
        self.assertEqual(passed_user, LEARNER_ID)
        self.assertEqual(passed_program.total_weeks, 6)

    def test_program_route_rejects_out_of_range_weeks(self):
        response = self.request(
            "POST",
            "/api/admin/users/{id}/programs",
            uid=ADMIN_ID,
            body={
                "company_id": str(uuid4()),
                "role_id": str(uuid4()),
                "total_weeks": 99,
            },
        )
        self.assertEqual(response.status_code, 422)

    # --- deletion -------------------------------------------------------------

    def test_admin_can_delete_a_learner(self):
        response = self.request("DELETE", "/api/admin/users/{id}", uid=ADMIN_ID)
        self.assertEqual(response.status_code, 204)
        self.admin_client.auth.admin.delete_user.assert_called_once_with(
            str(LEARNER_ID)
        )

    def test_administrator_accounts_cannot_be_deleted(self):
        for uid in (OTHER_ADMIN_ID, ADMIN_ID):
            with self.subTest(target=str(uid)):
                response = self.client.request(
                    "DELETE",
                    f"/api/admin/users/{uid}",
                    headers=self.auth_headers(ADMIN_ID),
                )
                self.assertEqual(response.status_code, 403)
        self.admin_client.auth.admin.delete_user.assert_not_called()

    def test_unknown_user_maps_to_404(self):
        missing = Exception("not found")
        missing.status = 404  # type: ignore[attr-defined]
        self.admin_client.auth.admin.delete_user.side_effect = missing
        response = self.request("DELETE", "/api/admin/users/{id}", uid=ADMIN_ID)
        self.assertEqual(response.status_code, 404)

    def test_unexpected_deletion_failure_returns_502(self):
        self.admin_client.auth.admin.delete_user.side_effect = RuntimeError("boom")
        response = self.request("DELETE", "/api/admin/users/{id}", uid=ADMIN_ID)
        self.assertEqual(response.status_code, 502)
        self.assertNotIn("boom", response.text)


class ProfileAdminFlagTests(TestCase):
    """The UI gate mirrors a server-computed flag rather than a client guess."""

    def setUp(self):
        self.cfg = settings()
        for target in ("app.api.routes.auth.get_settings",):
            p = patch(target, return_value=self.cfg)
            p.start()
            self.addCleanup(p.stop)

    def profile_row(self, uid: UUID) -> dict:
        return {
            "id": str(uid),
            "full_name": "Someone",
            "created_at": "2024-01-01T00:00:00+00:00",
            "updated_at": "2024-01-01T00:00:00+00:00",
        }

    def test_profile_is_admin_only_for_allowlisted_accounts(self):
        from app.api.routes.auth import _get_profile

        with patch("app.api.routes.auth.get_supabase_admin") as supabase:
            supabase.return_value.table.side_effect = (
                lambda name: table_result([self.profile_row(ADMIN_ID)])
            )
            admin_profile = _get_profile(str(ADMIN_ID), "admin@example.com")

        with patch("app.api.routes.auth.get_supabase_admin") as supabase:
            supabase.return_value.table.side_effect = (
                lambda name: table_result([self.profile_row(LEARNER_ID)])
            )
            learner_profile = _get_profile(str(LEARNER_ID), "learner@example.com")

        self.assertTrue(admin_profile.is_admin)
        self.assertFalse(learner_profile.is_admin)

    def test_missing_profile_returns_none(self):
        from app.api.routes.auth import _get_profile

        with patch("app.api.routes.auth.get_supabase_admin") as supabase:
            supabase.return_value.table.side_effect = lambda name: table_result([])
            self.assertIsNone(_get_profile(str(ADMIN_ID), "admin@example.com"))
