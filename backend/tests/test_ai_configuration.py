"""Regression checks for optional providers. No network calls or local .env needed."""
import os
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, Mock, patch

import httpx
from openai import NotFoundError, RateLimitError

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
