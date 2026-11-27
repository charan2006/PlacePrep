// Core Types
export interface User {
  id: string;
  email?: string;
  created_at?: string;
  user_metadata?: Record<string, unknown>;
}

export type ExperienceLevel = 'fresher' | '1-3' | '3-5' | '5+';

export interface Profile {
  is_admin?: boolean;
  id: string;
  email?: string | null;
  full_name?: string | null;
  avatar_url?: string | null;
  target_company?: string | null;
  target_role?: string | null;
  resume_text?: string | null;
  jd_text?: string | null;
  experience_level?: ExperienceLevel | null;
  created_at: string;
  updated_at: string;
}

export interface ProfileUpdate {
  full_name?: string | null;
  avatar_url?: string | null;
  target_company?: string | null;
  target_role?: string | null;
  resume_text?: string | null;
  jd_text?: string | null;
  experience_level?: ExperienceLevel | null;
}

export interface DirectoryUser {
  id: string;
  email: string | null;
  full_name: string | null;
  created_at: string;
  is_admin: boolean;
}

export interface AdminUserReport {
  progress: ProgressSummary;
  programs: PrepProgram[];
}

export interface AuthSession {
  access_token: string;
  refresh_token: string;
  expires_in?: number;
  expires_at?: number;
  token_type?: string;
}

export interface AuthResponse {
  user: User;
  session: AuthSession;
  profile: Profile | null;
}

// Company & Role Types
export interface Company {
  id: string;
  name: string;
  slug: string;
  description?: string;
  interview_process: Record<string, unknown>;
  known_topics: string[];
  difficulty_calibration: Record<string, unknown>;
  website_url?: string;
  logo_url?: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export type RoleLevel = 'intern' | 'junior' | 'mid' | 'senior' | 'staff' | 'principal';

export interface Role {
  id: string;
  company_id: string;
  title: string;
  level: RoleLevel;
  focus_areas: string[];
  description?: string;
  created_at: string;
  updated_at: string;
}

export interface CompanyResearch {
  is_real: boolean;
  canonical_name: string;
  industry?: string | null;
  hq?: string | null;
  website_url?: string | null;
  description?: string | null;
  interview_process: Record<string, unknown>;
  known_topics: string[];
  difficulty_calibration: Record<string, unknown>;
  sources: string[];
  confidence: number;
}

export interface CompanyResolveResult {
  company: Company;
  research: CompanyResearch;
  is_new: boolean;
}

export interface RoleSuggestion {
  title: string;
  level: RoleLevel;
  focus_areas: string[];
  description?: string | null;
}

// Question Types
export type Difficulty = 'easy' | 'medium' | 'hard';
export type QuestionType = 'coding' | 'system-design' | 'behavioral' | 'sql' | 'mcq';

export interface QuestionExample {
  input?: unknown;
  output?: unknown;
  explanation?: string;
  options?: string[];
  answer?: string;
}

export interface Question {
  id: string;
  company_id?: string | null;
  role_id?: string | null;
  topic: string;
  subtopic?: string | null;
  difficulty: Difficulty;
  type: QuestionType;
  title: string;
  description: string;
  constraints?: string | null;
  examples: QuestionExample[];
  starter_code: Record<string, string>;
  solution?: string | null;
  explanation?: string | null;
  time_limit_minutes: number;
  tags: string[];
  source: 'seeded' | 'ai-generated' | 'community';
  verified: boolean;
  created_at: string;
  updated_at: string;
}

export interface QuestionSubmit {
  code: string;
  language: string;
}

export interface TestResult {
  test_case: number;
  input: unknown;
  expected: unknown;
  actual: string;
  passed: boolean;
  error?: string | null;
  execution_time_ms: number;
  memory_used_mb: number;
  engine?: string;
}

export interface QuestionResponse {
  passed: boolean;
  passed_testcases: number;
  total_testcases: number;
  test_results: TestResult[];
  execution_time_ms: number;
  memory_used_mb: number;
  ai_feedback?: string | null;
}

export interface QuestionSolution {
  solution: string | null;
  explanation: string | null;
  starter_code: Record<string, string>;
}

// Prep Program Types
export interface PrepProgram {
  id: string;
  user_id: string;
  company_name?: string | null;
  role_title?: string | null;
  company_id?: string | null;
  role_id?: string | null;
  status: 'active' | 'completed' | 'paused';
  current_week: number;
  total_weeks: number;
  focus_areas: Record<string, unknown>;
  generated_by: 'ai' | 'manual';
  created_at: string;
  updated_at: string;
}

export type ModuleStatus = 'locked' | 'in-progress' | 'completed';

export interface PrepModule {
  id: string;
  program_id: string;
  week_number: number;
  title: string;
  description?: string | null;
  topics: string[];
  learning_objectives: string[];
  estimated_hours: number;
  status: ModuleStatus;
  completed_at?: string | null;
  created_at: string;
  updated_at: string;
}

export interface ModuleWithQuestions {
  module: PrepModule;
  questions: Question[];
}

export interface ModuleQuestion {
  id: string;
  module_id: string;
  question_id: string;
  order_index: number;
  is_required: boolean;
  created_at: string;
}

// Practice Types
export type PracticeStatus = 'attempted' | 'solved' | 'skipped' | 'in-progress';

export interface PracticeSession {
  id: string;
  user_id: string;
  question_id: string;
  module_id?: string | null;
  status: PracticeStatus;
  user_code?: string | null;
  language: string;
  time_spent_seconds: number;
  passed_testcases: number;
  total_testcases: number;
  test_results: TestResult[];
  ai_feedback?: string | null;
  created_at: string;
  updated_at: string;
}

// Exam Types
export type ExamStatus = 'scheduled' | 'in-progress' | 'completed' | 'expired';

export interface MockExam {
  id: string;
  user_id: string;
  program_id?: string | null;
  status: ExamStatus;
  questions: string[];
  question_order: string[];
  time_limit_minutes: number;
  started_at?: string | null;
  completed_at?: string | null;
  score: Record<string, number>;
  overall_score?: number | null;
  feedback?: string | null;
  created_at: string;
  updated_at: string;
}

export interface ExamWithQuestions {
  exam: MockExam;
  questions: Question[];
}

export interface ExamAttempt {
  id: string;
  exam_id: string;
  question_id: string;
  user_code: string;
  language: string;
  passed: boolean;
  passed_testcases: number;
  total_testcases: number;
  test_results: TestResult[];
  time_spent_seconds: number;
  submitted_at: string;
}

export interface ExamResults {
  exam_id: string;
  overall_score: number;
  topic_scores: Record<string, number>;
  total_questions: number;
  passed_questions: number;
  time_taken_minutes: number;
  feedback: string;
  strengths: string[];
  weaknesses: string[];
  recommendations: string[];
}

// Progress Types
export type MasteryLevel = 'novice' | 'learning' | 'proficient' | 'expert';

export interface UserProgress {
  id: string;
  user_id: string;
  topic: string;
  subtopic?: string | null;
  questions_attempted: number;
  questions_solved: number;
  total_time_seconds: number;
  avg_time_seconds: number;
  mastery_level: MasteryLevel;
  last_practiced?: string | null;
  streak_days: number;
  max_streak_days: number;
  created_at: string;
  updated_at: string;
}

export interface ProgressTopic {
  topic: string;
  subtopic?: string | null;
  questions_attempted: number;
  questions_solved: number;
  mastery_level: MasteryLevel;
  mastery_percentage: number;
  avg_time_seconds: number;
  last_practiced?: string | null;
}

export interface ProgressSummary {
  total_questions_attempted: number;
  total_questions_solved: number;
  overall_mastery: string;
  topics: ProgressTopic[];
  weekly_activity: Array<{
    week: string;
    week_start: string;
    daily_solved: number[];
    time_seconds: number;
    questions_attempted: number;
    questions_solved: number;
    time_hours: number;
  }>;
  streak_days: number;
  max_streak_days: number;
}

// API Types
export interface ApiError {
  detail: string;
}

export interface PaginatedResponse<T> {
  data: T[];
  total: number;
  page: number;
  limit: number;
}
