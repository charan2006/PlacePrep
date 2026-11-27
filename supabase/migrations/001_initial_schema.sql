-- PlacePrep Database Schema
-- Version: 1.0.0
-- Description: Initial schema for placement preparation application

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- ============================================
-- PROFILES (extends Supabase auth.users)
-- ============================================
CREATE TABLE profiles (
    id UUID REFERENCES auth.users ON DELETE CASCADE PRIMARY KEY,
    full_name TEXT,
    avatar_url TEXT,
    target_company TEXT,
    target_role TEXT,
    resume_text TEXT,
    jd_text TEXT,
    experience_level TEXT CHECK (experience_level IN ('fresher', '1-3', '3-5', '5+')),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Enable RLS
ALTER TABLE profiles ENABLE ROW LEVEL SECURITY;

-- Profiles policies
CREATE POLICY "Users can view own profile" ON profiles
    FOR SELECT USING (auth.uid() = id);

CREATE POLICY "Users can update own profile" ON profiles
    FOR UPDATE USING (auth.uid() = id);

CREATE POLICY "Users can insert own profile" ON profiles
    FOR INSERT WITH CHECK (auth.uid() = id);

-- Trigger to auto-create profile on user signup
CREATE OR REPLACE FUNCTION public.handle_new_user()
RETURNS TRIGGER AS $$
BEGIN
    INSERT INTO public.profiles (id, full_name, avatar_url)
    VALUES (NEW.id, NEW.raw_user_meta_data->>'full_name', NEW.raw_user_meta_data->>'avatar_url');
    RETURN NEW;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

CREATE TRIGGER on_auth_user_created
    AFTER INSERT ON auth.users
    FOR EACH ROW EXECUTE FUNCTION public.handle_new_user();

-- ============================================
-- COMPANIES
-- ============================================
CREATE TABLE companies (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    name TEXT UNIQUE NOT NULL,
    slug TEXT UNIQUE NOT NULL,
    description TEXT,
    interview_process JSONB DEFAULT '{}',
    known_topics TEXT[] DEFAULT '{}',
    difficulty_calibration JSONB DEFAULT '{}',
    website_url TEXT,
    logo_url TEXT,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Enable RLS
ALTER TABLE companies ENABLE ROW LEVEL SECURITY;

-- Companies policies (public read for active companies)
CREATE POLICY "Anyone can view active companies" ON companies
    FOR SELECT USING (is_active = TRUE);

-- ============================================
-- ROLES
-- ============================================
CREATE TABLE roles (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    company_id UUID REFERENCES companies(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    level TEXT CHECK (level IN ('intern', 'junior', 'mid', 'senior', 'staff', 'principal')),
    focus_areas TEXT[] DEFAULT '{}',
    description TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(company_id, title, level)
);

-- Enable RLS
ALTER TABLE roles ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Anyone can view roles for active companies" ON roles
    FOR SELECT USING (
        EXISTS (SELECT 1 FROM companies WHERE companies.id = roles.company_id AND companies.is_active = TRUE)
    );

-- ============================================
-- QUESTIONS
-- ============================================
CREATE TABLE questions (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    company_id UUID REFERENCES companies(id) ON DELETE SET NULL,
    role_id UUID REFERENCES roles(id) ON DELETE SET NULL,
    topic TEXT NOT NULL,
    subtopic TEXT,
    difficulty TEXT CHECK (difficulty IN ('easy', 'medium', 'hard')) NOT NULL,
    type TEXT CHECK (type IN ('coding', 'system-design', 'behavioral', 'sql', 'mcq')) NOT NULL,
    title TEXT NOT NULL,
    description TEXT NOT NULL,
    constraints TEXT,
    examples JSONB DEFAULT '[]',
    starter_code JSONB DEFAULT '{}', -- language -> code
    solution TEXT,
    explanation TEXT,
    time_limit_minutes INT DEFAULT 30,
    tags TEXT[] DEFAULT '{}',
    source TEXT CHECK (source IN ('seeded', 'ai-generated', 'community')) DEFAULT 'seeded',
    verified BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Enable RLS
ALTER TABLE questions ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Anyone can view verified questions" ON questions
    FOR SELECT USING (verified = TRUE);

-- Indexes for questions
CREATE INDEX idx_questions_company_topic ON questions(company_id, topic, difficulty);
CREATE INDEX idx_questions_role_topic ON questions(role_id, topic, difficulty);
CREATE INDEX idx_questions_type_difficulty ON questions(type, difficulty);
CREATE INDEX idx_questions_tags ON questions USING GIN(tags);

-- ============================================
-- PREP PROGRAMS
-- ============================================
CREATE TABLE prep_programs (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    user_id UUID REFERENCES profiles(id) ON DELETE CASCADE,
    company_id UUID REFERENCES companies(id) ON DELETE SET NULL,
    role_id UUID REFERENCES roles(id) ON DELETE SET NULL,
    status TEXT CHECK (status IN ('active', 'completed', 'paused')) DEFAULT 'active',
    current_week INT DEFAULT 1,
    total_weeks INT DEFAULT 8,
    focus_areas JSONB DEFAULT '{}',
    generated_by TEXT CHECK (generated_by IN ('ai', 'manual')) DEFAULT 'ai',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Enable RLS
ALTER TABLE prep_programs ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Users can view own prep programs" ON prep_programs
    FOR SELECT USING (auth.uid() = user_id);

CREATE POLICY "Users can create own prep programs" ON prep_programs
    FOR INSERT WITH CHECK (auth.uid() = user_id);

CREATE POLICY "Users can update own prep programs" ON prep_programs
    FOR UPDATE USING (auth.uid() = user_id);

-- ============================================
-- PREP MODULES (Weekly modules)
-- ============================================
CREATE TABLE prep_modules (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    program_id UUID REFERENCES prep_programs(id) ON DELETE CASCADE,
    week_number INT NOT NULL,
    title TEXT NOT NULL,
    description TEXT,
    topics TEXT[] DEFAULT '{}',
    learning_objectives TEXT[] DEFAULT '{}',
    estimated_hours INT DEFAULT 10,
    status TEXT CHECK (status IN ('locked', 'in-progress', 'completed')) DEFAULT 'locked',
    completed_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(program_id, week_number)
);

-- Enable RLS
ALTER TABLE prep_modules ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Users can view modules of own programs" ON prep_modules
    FOR SELECT USING (
        EXISTS (SELECT 1 FROM prep_programs WHERE prep_programs.id = prep_modules.program_id AND prep_programs.user_id = auth.uid())
    );

CREATE POLICY "Users can update modules of own programs" ON prep_modules
    FOR UPDATE USING (
        EXISTS (SELECT 1 FROM prep_programs WHERE prep_programs.id = prep_modules.program_id AND prep_programs.user_id = auth.uid())
    );

-- ============================================
-- MODULE QUESTIONS (Questions assigned to modules)
-- ============================================
CREATE TABLE module_questions (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    module_id UUID REFERENCES prep_modules(id) ON DELETE CASCADE,
    question_id UUID REFERENCES questions(id) ON DELETE CASCADE,
    order_index INT DEFAULT 0,
    is_required BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(module_id, question_id)
);

-- Enable RLS
ALTER TABLE module_questions ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Users can view module questions of own programs" ON module_questions
    FOR SELECT USING (
        EXISTS (
            SELECT 1 FROM prep_modules
            JOIN prep_programs ON prep_programs.id = prep_modules.program_id
            WHERE prep_modules.id = module_questions.module_id
            AND prep_programs.user_id = auth.uid()
        )
    );

-- ============================================
-- PRACTICE SESSIONS
-- ============================================
CREATE TABLE practice_sessions (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    user_id UUID REFERENCES profiles(id) ON DELETE CASCADE,
    question_id UUID REFERENCES questions(id) ON DELETE CASCADE,
    module_id UUID REFERENCES prep_modules(id) ON DELETE SET NULL,
    status TEXT CHECK (status IN ('attempted', 'solved', 'skipped', 'in-progress')) DEFAULT 'in-progress',
    user_code TEXT,
    language TEXT DEFAULT 'python',
    time_spent_seconds INT DEFAULT 0,
    passed_testcases INT DEFAULT 0,
    total_testcases INT DEFAULT 0,
    test_results JSONB DEFAULT '[]',
    ai_feedback TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Enable RLS
ALTER TABLE practice_sessions ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Users can view own practice sessions" ON practice_sessions
    FOR SELECT USING (auth.uid() = user_id);

CREATE POLICY "Users can create own practice sessions" ON practice_sessions
    FOR INSERT WITH CHECK (auth.uid() = user_id);

CREATE POLICY "Users can update own practice sessions" ON practice_sessions
    FOR UPDATE USING (auth.uid() = user_id);

-- Indexes
CREATE INDEX idx_practice_user_question ON practice_sessions(user_id, question_id);
CREATE INDEX idx_practice_user_module ON practice_sessions(user_id, module_id);

-- ============================================
-- MOCK EXAMS
-- ============================================
CREATE TABLE mock_exams (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    user_id UUID REFERENCES profiles(id) ON DELETE CASCADE,
    program_id UUID REFERENCES prep_programs(id) ON DELETE SET NULL,
    status TEXT CHECK (status IN ('scheduled', 'in-progress', 'completed', 'expired')) DEFAULT 'scheduled',
    questions UUID[] DEFAULT '{}',
    question_order UUID[] DEFAULT '{}',
    time_limit_minutes INT DEFAULT 120,
    started_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,
    score JSONB DEFAULT '{}',
    overall_score DECIMAL(5,2),
    feedback TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Enable RLS
ALTER TABLE mock_exams ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Users can view own mock exams" ON mock_exams
    FOR SELECT USING (auth.uid() = user_id);

CREATE POLICY "Users can create own mock exams" ON mock_exams
    FOR INSERT WITH CHECK (auth.uid() = user_id);

CREATE POLICY "Users can update own mock exams" ON mock_exams
    FOR UPDATE USING (auth.uid() = user_id);

-- ============================================
-- EXAM ATTEMPTS
-- ============================================
CREATE TABLE exam_attempts (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    exam_id UUID REFERENCES mock_exams(id) ON DELETE CASCADE,
    question_id UUID REFERENCES questions(id) ON DELETE CASCADE,
    user_code TEXT,
    language TEXT DEFAULT 'python',
    passed BOOLEAN DEFAULT FALSE,
    passed_testcases INT DEFAULT 0,
    total_testcases INT DEFAULT 0,
    test_results JSONB DEFAULT '[]',
    time_spent_seconds INT DEFAULT 0,
    submitted_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(exam_id, question_id)
);

-- Enable RLS
ALTER TABLE exam_attempts ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Users can view attempts for own exams" ON exam_attempts
    FOR SELECT USING (
        EXISTS (SELECT 1 FROM mock_exams WHERE mock_exams.id = exam_attempts.exam_id AND mock_exams.user_id = auth.uid())
    );

CREATE POLICY "Users can create attempts for own exams" ON exam_attempts
    FOR INSERT WITH CHECK (
        EXISTS (SELECT 1 FROM mock_exams WHERE mock_exams.id = exam_attempts.exam_id AND mock_exams.user_id = auth.uid())
    );

-- ============================================
-- USER PROGRESS
-- ============================================
CREATE TABLE user_progress (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    user_id UUID REFERENCES profiles(id) ON DELETE CASCADE,
    topic TEXT NOT NULL,
    subtopic TEXT DEFAULT '',
    questions_attempted INT DEFAULT 0,
    questions_solved INT DEFAULT 0,
    total_time_seconds INT DEFAULT 0,
    avg_time_seconds DECIMAL(10,2) DEFAULT 0,
    mastery_level TEXT CHECK (mastery_level IN ('novice', 'learning', 'proficient', 'expert')) DEFAULT 'novice',
    last_practiced TIMESTAMPTZ,
    streak_days INT DEFAULT 0,
    max_streak_days INT DEFAULT 0,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(user_id, topic, subtopic)
);

-- Enable RLS
ALTER TABLE user_progress ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Users can view own progress" ON user_progress
    FOR SELECT USING (auth.uid() = user_id);

CREATE POLICY "Users can insert own progress" ON user_progress
    FOR INSERT WITH CHECK (auth.uid() = user_id);

CREATE POLICY "Users can update own progress" ON user_progress
    FOR UPDATE USING (auth.uid() = user_id);

-- Indexes
CREATE INDEX idx_progress_user_topic ON user_progress(user_id, topic);

-- ============================================
-- UPDATED_AT TRIGGERS
-- ============================================
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER update_profiles_updated_at BEFORE UPDATE ON profiles FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_companies_updated_at BEFORE UPDATE ON companies FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_roles_updated_at BEFORE UPDATE ON roles FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_questions_updated_at BEFORE UPDATE ON questions FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_prep_programs_updated_at BEFORE UPDATE ON prep_programs FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_prep_modules_updated_at BEFORE UPDATE ON prep_modules FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_practice_sessions_updated_at BEFORE UPDATE ON practice_sessions FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_mock_exams_updated_at BEFORE UPDATE ON mock_exams FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_user_progress_updated_at BEFORE UPDATE ON user_progress FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- ============================================
-- GRANT PRIVILEGES
-- ============================================
-- Grant necessary privileges to service_role, authenticated, and anon roles for RLS to work
GRANT USAGE ON SCHEMA public TO service_role, authenticated, anon;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO service_role;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO authenticated;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO anon;
GRANT EXECUTE ON ALL FUNCTIONS IN SCHEMA public TO service_role, authenticated, anon;

-- Set default grants for future tables
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL PRIVILEGES ON TABLES TO service_role;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO authenticated;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON TABLES TO anon;

-- ============================================
-- SEED DATA: Top Companies
-- ============================================
INSERT INTO companies (name, slug, description, interview_process, known_topics, difficulty_calibration, website_url) VALUES
('Google', 'google', 'Google LLC is an American multinational technology company',
 '{"stages": ["phone_screen", "on_site"], "duration_weeks": 4, "format": "coding + system_design + behavioral"}',
 '{"arrays", "strings", "linked-lists", "trees", "graphs", "dynamic-programming", "system-design", "behavioral"}',
 '{"arrays": {"easy": 0.3, "medium": 0.5, "hard": 0.2}, "trees": {"easy": 0.2, "medium": 0.5, "hard": 0.3}, "dynamic-programming": {"easy": 0.1, "medium": 0.4, "hard": 0.5}}',
 'https://google.com'),

('Microsoft', 'microsoft', 'Microsoft Corporation is an American multinational technology corporation',
 '{"stages": ["phone_screen", "on_site"], "duration_weeks": 3, "format": "coding + system_design + behavioral"}',
 '{"arrays", "strings", "trees", "graphs", "dynamic-programming", "system-design", "behavioral", "oop"}',
 '{"arrays": {"easy": 0.4, "medium": 0.4, "hard": 0.2}, "trees": {"easy": 0.3, "medium": 0.5, "hard": 0.2}, "dynamic-programming": {"easy": 0.2, "medium": 0.5, "hard": 0.3}}',
 'https://microsoft.com'),

('Amazon', 'amazon', 'Amazon.com, Inc. is an American multinational technology company',
 '{"stages": ["phone_screen", "on_site"], "duration_weeks": 3, "format": "coding + system_design + behavioral + lp"}',
 '{"arrays", "strings", "trees", "graphs", "dynamic-programming", "system-design", "behavioral", "leadership-principles"}',
 '{"arrays": {"easy": 0.3, "medium": 0.5, "hard": 0.2}, "graphs": {"easy": 0.2, "medium": 0.5, "hard": 0.3}, "dynamic-programming": {"easy": 0.1, "medium": 0.4, "hard": 0.5}}',
 'https://amazon.com'),

('Meta', 'meta', 'Meta Platforms, Inc. is an American multinational technology conglomerate',
 '{"stages": ["phone_screen", "on_site"], "duration_weeks": 4, "format": "coding + system_design + behavioral"}',
 '{"arrays", "strings", "trees", "graphs", "dynamic-programming", "system-design", "behavioral", "sql"}',
 '{"arrays": {"easy": 0.3, "medium": 0.5, "hard": 0.2}, "graphs": {"easy": 0.2, "medium": 0.5, "hard": 0.3}, "dynamic-programming": {"easy": 0.1, "medium": 0.4, "hard": 0.5}}',
 'https://meta.com'),

('Apple', 'apple', 'Apple Inc. is an American multinational technology company',
 '{"stages": ["phone_screen", "on_site"], "duration_weeks": 4, "format": "coding + system_design + behavioral"}',
 '{"arrays", "strings", "trees", "graphs", "dynamic-programming", "system-design", "behavioral", "oop"}',
 '{"arrays": {"easy": 0.4, "medium": 0.4, "hard": 0.2}, "trees": {"easy": 0.3, "medium": 0.5, "hard": 0.2}, "system-design": {"easy": 0.1, "medium": 0.4, "hard": 0.5}}',
 'https://apple.com'),

('Netflix', 'netflix', 'Netflix, Inc. is an American subscription streaming service and production company',
 '{"stages": ["phone_screen", "on_site"], "duration_weeks": 3, "format": "coding + system_design + behavioral"}',
 '{"arrays", "strings", "trees", "graphs", "dynamic-programming", "system-design", "behavioral", "sql"}',
 '{"system-design": {"easy": 0.1, "medium": 0.3, "hard": 0.6}, "graphs": {"easy": 0.2, "medium": 0.5, "hard": 0.3}}',
 'https://netflix.com'),

('Uber', 'uber', 'Uber Technologies, Inc. is an American mobility as a service provider',
 '{"stages": ["phone_screen", "on_site"], "duration_weeks": 3, "format": "coding + system_design + behavioral"}',
 '{"arrays", "strings", "trees", "graphs", "dynamic-programming", "system-design", "behavioral", "sql"}',
 '{"system-design": {"easy": 0.1, "medium": 0.4, "hard": 0.5}, "graphs": {"easy": 0.2, "medium": 0.5, "hard": 0.3}}',
 'https://uber.com'),

('Airbnb', 'airbnb', 'Airbnb, Inc. is an American company operating an online marketplace for lodging',
 '{"stages": ["phone_screen", "on_site"], "duration_weeks": 3, "format": "coding + system_design + behavioral"}',
 '{"arrays", "strings", "trees", "graphs", "dynamic-programming", "system-design", "behavioral", "sql", "product-sense"}',
 '{"system-design": {"easy": 0.1, "medium": 0.4, "hard": 0.5}, "product-sense": {"easy": 0.2, "medium": 0.5, "hard": 0.3}}',
 'https://airbnb.com'),

('Stripe', 'stripe', 'Stripe, Inc. is an Irish-American financial services and software company',
 '{"stages": ["phone_screen", "on_site"], "duration_weeks": 3, "format": "coding + system_design + behavioral"}',
 '{"arrays", "strings", "trees", "graphs", "dynamic-programming", "system-design", "behavioral", "api-design"}',
 '{"system-design": {"easy": 0.1, "medium": 0.3, "hard": 0.6}, "api-design": {"easy": 0.2, "medium": 0.5, "hard": 0.3}}',
 'https://stripe.com'),

('OpenAI', 'openai', 'OpenAI is an American artificial intelligence research laboratory',
 '{"stages": ["phone_screen", "on_site"], "duration_weeks": 4, "format": "coding + ml_system_design + behavioral + research"}',
 '{"arrays", "strings", "trees", "graphs", "dynamic-programming", "ml-system-design", "behavioral", "research", "deep-learning"}',
 '{"ml-system-design": {"easy": 0.1, "medium": 0.3, "hard": 0.6}, "deep-learning": {"easy": 0.1, "medium": 0.4, "hard": 0.5}}',
 'https://openai.com');

-- ============================================
-- SEED DATA: Roles for each company
-- ============================================
INSERT INTO roles (company_id, title, level, focus_areas)
SELECT c.id, 'Software Engineer', 'junior', '{"arrays", "strings", "trees", "hash-tables", "sorting", "basic-algorithms"}'
FROM companies c WHERE c.slug IN ('google', 'microsoft', 'amazon', 'meta', 'apple', 'netflix', 'uber', 'airbnb', 'stripe');

INSERT INTO roles (company_id, title, level, focus_areas)
SELECT c.id, 'Software Engineer', 'mid', '{"arrays", "strings", "trees", "graphs", "dynamic-programming", "system-design", "concurrency"}'
FROM companies c WHERE c.slug IN ('google', 'microsoft', 'amazon', 'meta', 'apple', 'netflix', 'uber', 'airbnb', 'stripe');

INSERT INTO roles (company_id, title, level, focus_areas)
SELECT c.id, 'Software Engineer', 'senior', '{"system-design", "distributed-systems", "architecture", "leadership", "mentoring", "graphs", "dynamic-programming"}'
FROM companies c WHERE c.slug IN ('google', 'microsoft', 'amazon', 'meta', 'apple', 'netflix', 'uber', 'airbnb', 'stripe');

INSERT INTO roles (company_id, title, level, focus_areas)
SELECT c.id, 'Machine Learning Engineer', 'junior', '{"python", "numpy", "pandas", "scikit-learn", "basic-ml", "deep-learning-basics", "data-structures"}'
FROM companies c WHERE c.slug IN ('google', 'meta', 'apple', 'uber', 'airbnb', 'stripe', 'openai');

INSERT INTO roles (company_id, title, level, focus_areas)
SELECT c.id, 'Machine Learning Engineer', 'mid', '{"deep-learning", "ml-system-design", "model-deployment", "feature-engineering", "mlops", "transformers"}'
FROM companies c WHERE c.slug IN ('google', 'meta', 'apple', 'uber', 'airbnb', 'stripe', 'openai');

-- For OpenAI, add research roles
INSERT INTO roles (company_id, title, level, focus_areas)
SELECT c.id, 'Research Scientist', 'junior', '{"deep-learning", "research-methodology", "paper-reading", "experimentation", "mathematics"}'
FROM companies c WHERE c.slug = 'openai';

INSERT INTO roles (company_id, title, level, focus_areas)
SELECT c.id, 'Research Scientist', 'senior', '{"deep-learning", "research-leadership", "publication-record", "novel-architectures", "mathematics"}'
FROM companies c WHERE c.slug = 'openai';