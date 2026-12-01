"""Regression checks for optional providers. No network calls or local .env needed."""
import os
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, Mock, patch

import httpx
from openai import InternalServerError, NotFoundError, RateLimitError

from app.core.config import Settings
from app.services.ai_service import AIService
from app.models.ai import JDAnalysis, ResumeAnalysis


def service(**providers):
    with patch.dict(os.environ, {}, clear=True):
        settings = Settings(_env_file=None, SUPABASE_URL='http://localhost',
                            SUPABASE_ANON_KEY='test', SUPABASE_SERVICE_ROLE_KEY='test',
                            DATABASE_URL='postgresql://localhost/test', **providers)
    with patch('app.services.ai_service.get_settings', return_value=settings), \
            patch('app.services.ai_service.AsyncOpenAI', side_effect=lambda **kw: Mock()):
        return AIService()


def chunked(content, finish_reason):
    """A chat.completions response carrying an explicit finish_reason."""
    response = Mock()
    response.choices = [Mock()]
    response.choices[0].finish_reason = finish_reason
    response.choices[0].message.content = content
    return response


class ProviderTests(IsolatedAsyncioTestCase):
    async def test_no_keys_can_generate_plan(self):
        ai = service()
        self.assertFalse(ai.available)
        resume = await ai.analyze_resume('Python and SQL')
        jd = await ai.analyze_jd('Data engineer with SQL experience')
        plan = await ai.generate_prep_plan(resume, jd, None, None, total_weeks=4)
        self.assertEqual([w['week_number'] for w in plan['weekly_plan']], [1, 2, 3, 4])

    async def test_gemini_only(self):
        ai = service(GEMINI_API_KEY='test', GEMINI_MODEL='test-model')
        self.assertTrue(ai.available)
        response = Mock()
        response.choices = [Mock()]
        response.choices[0].message.content = 'ok'
        ai.gemini_client.chat.completions.create = AsyncMock(return_value=response)
        self.assertEqual(await ai._call_llm('test'), 'ok')
        self.assertEqual(ai.gemini_client.chat.completions.create.call_args.kwargs['model'], 'test-model')

    async def test_rate_limit_falls_back_without_repeating_request(self):
        ai = service(GROQ_API_KEY='test')
        response = httpx.Response(429, headers={'retry-after': '30'},
                                  request=httpx.Request('POST', 'https://example.test'))
        create = AsyncMock(side_effect=RateLimitError('quota exceeded', response=response, body=None))
        ai.groq_client.chat.completions.create = create
        resume = await ai.analyze_resume('Python')
        jd = await ai.analyze_jd('Data engineer')
        plan = await ai.generate_prep_plan(resume, jd, None, None, total_weeks=4)
        self.assertEqual(len(plan['weekly_plan']), 4)
        create.assert_awaited_once()
        self.assertTrue(
            all(c.kwargs['max_tokens'] <= ai.settings.GROQ_MAX_OUTPUT_TOKENS
                for c in create.call_args_list),
            create.call_args_list,
        )

    async def test_analyst_plan_when_both_providers_fail(self):
        ai = service(GROQ_API_KEY='test', GEMINI_API_KEY='test')
        req = httpx.Request('POST', 'https://example.test')
        ai.groq_client.chat.completions.create = AsyncMock(side_effect=RateLimitError(
            'Please try again in 31.32s.', response=httpx.Response(429, request=req), body=None))
        ai.gemini_client.chat.completions.create = AsyncMock(side_effect=NotFoundError(
            'Model not found', response=httpx.Response(404, request=req), body=None))
        resume = ResumeAnalysis(skills=[], tech_stack=['react', 'node.js'], projects=[],
                                education=[], keywords=[], gaps=['Limited exposure to advanced machine learning frameworks'])
        jd = JDAnalysis(required_skills=['SQL', 'Docker'], preferred_skills=[], keywords=[],
                        experience_level='fresher', role_type='data-engineer', topics=['linux', 'power-bi'])
        with patch('app.services.ai_service.monotonic', return_value=100):
            plan = await ai.generate_prep_plan(resume, jd, None, None, role_title='Data Analyst',
                                               company_name='Uber', company_known_topics=['graphs', 'trees'])
            self.assertFalse(ai.available)
            self.assertAlmostEqual(ai.groq_retry_at, 131.32)
            with self.assertRaises(RuntimeError):
                await ai._call_llm('next question batch')
        weeks = plan['weekly_plan']
        self.assertEqual(len(weeks), 8)
        self.assertEqual(weeks[0]['topics'][0], 'sql')
        self.assertTrue(all(len(w['topics']) <= 3 for w in weeks))
        self.assertTrue({'statistics', 'power-bi'} <= set(plan['focus_areas']))
        self.assertFalse({'linux', 'react', 'graphs'} & {t for w in weeks for t in w['topics']})
        ai.groq_client.chat.completions.create.assert_awaited_once()
        ai.gemini_client.chat.completions.create.assert_awaited_once()

    async def test_daily_quota_cooldown_from_gemini_error_body(self):
        ai = service(GEMINI_API_KEY='test')
        ai.gemini_client.chat.completions.create = AsyncMock(side_effect=RateLimitError(
            'Error code: 429', response=httpx.Response(429, request=httpx.Request('POST', 'https://example.test')),
            body=[{'error': {'message': 'Please retry in 1h55m42.3s.'}}]))
        with patch('app.services.ai_service.monotonic', return_value=100):
            with self.assertRaises(RuntimeError):
                await ai._call_llm('generate')
            self.assertAlmostEqual(ai.gemini_retry_at, 100 + 3600 + 55*60 + 42.3)
            self.assertFalse(ai.available)

    async def test_per_day_quota_is_not_retried_every_minute(self):
        ai = service(OPENROUTER_API_KEY='test', OPENROUTER_MODELS='ernie:free')
        create = AsyncMock(side_effect=RateLimitError(
            'Rate limit exceeded: free-models-per-day. Add 10 credits',
            response=httpx.Response(429, request=httpx.Request('POST', 'https://example.test')),
            body=None))
        ai.openrouter_client.chat.completions.create = create
        with patch('app.services.ai_service.monotonic', return_value=100):
            for _ in range(3):
                with self.assertRaises(RuntimeError):
                    await ai._call_llm('{"weekly_plan": []}', json_mode=True)
            self.assertAlmostEqual(ai.openrouter_retry_at['ernie:free'], 100 + 3600)
            # A per-day quota must not be re-probed on every request.
            self.assertEqual(create.await_count, 1)
            with self.assertRaises(RuntimeError):
                await ai._call_llm('{"weekly_plan": []}', json_mode=True)
            self.assertEqual(create.await_count, 1)
            self.assertFalse(ai.available)

    async def test_truncated_body_names_the_budget_it_hit(self):
        ai = service(GROQ_API_KEY='test')
        ai.groq_client.chat.completions.create = AsyncMock(return_value=chunked('', 'length'))
        with self.assertRaises(RuntimeError) as ctx:
            await ai._call_llm('{"weekly_plan": []}', json_mode=True)
        self.assertIn('max_tokens=', str(ctx.exception))
        self.assertIn('GROQ_MAX_OUTPUT_TOKENS', str(ctx.exception))

    async def test_truncated_body_fails_over_instead_of_returning_garbage(self):
        ai = service(GROQ_API_KEY='test', GEMINI_API_KEY='test')
        ai.groq_client.chat.completions.create = AsyncMock(return_value=chunked('', 'length'))
        ai.gemini_client.chat.completions.create = AsyncMock(
            return_value=chunked('{"weekly_plan": [{"week_number": 1}]}', 'stop'))
        text = await ai._call_llm('{"weekly_plan": []}', json_mode=True)
        self.assertEqual(text, '{"weekly_plan": [{"week_number": 1}]}')
        ai.groq_client.chat.completions.create.assert_awaited_once()
        ai.gemini_client.chat.completions.create.assert_awaited_once()

    async def test_5xx_answer_pauses_the_provider_for_a_minute(self):
        ai = service(GEMINI_API_KEY='test')
        ai.gemini_client.chat.completions.create = AsyncMock(side_effect=InternalServerError(
            'service unavailable',
            response=httpx.Response(503, request=httpx.Request('POST', 'https://example.test')),
            body=None))
        with patch('app.services.ai_service.monotonic', return_value=100):
            with self.assertRaises(RuntimeError):
                await ai._call_llm('generate')
            self.assertAlmostEqual(ai.gemini_retry_at, 100 + AIService.UPSTREAM_COOLDOWN_SECONDS)
            self.assertFalse(ai.available)

    async def test_repeated_bad_bodies_cool_the_model_down(self):
        ai = service(OPENROUTER_API_KEY='test', OPENROUTER_MODELS='flaky:free')
        create = AsyncMock(return_value=chunked('definitely not json', 'stop'))
        ai.openrouter_client.chat.completions.create = create
        with patch('app.services.ai_service.monotonic', return_value=100):
            for _ in range(AIService.FAIL_COOLDOWN_AFTER):
                with self.assertRaises(RuntimeError):
                    await ai._call_llm('{"weekly_plan": []}', json_mode=True)
            self.assertEqual(create.await_count, AIService.FAIL_COOLDOWN_AFTER)
            self.assertAlmostEqual(
                ai.openrouter_retry_at['flaky:free'],
                100 + AIService.FAIL_COOLDOWN_SECONDS,
            )
            self.assertFalse(ai.available)
            with self.assertRaises(RuntimeError):
                await ai._call_llm('{"weekly_plan": []}', json_mode=True)
            self.assertEqual(create.await_count, AIService.FAIL_COOLDOWN_AFTER)
