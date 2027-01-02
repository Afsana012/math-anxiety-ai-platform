-- Math Anxiety Platform — PostgreSQL schema v1
-- Source: Final Report SRS §6.1 (p.88), DFD data stores D1–D4 (p.24)
-- Rules encoded: working memory stored separately; no raw webcam data;
-- gap rows require minimum evidence; screening stores all components + version.

CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- ============ D1: USERS ============
CREATE TABLE users (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  name VARCHAR(120) NOT NULL,
  email VARCHAR(160) NOT NULL UNIQUE,
  password_hash TEXT NOT NULL,
  role VARCHAR(20) NOT NULL CHECK (role IN ('student','teacher','admin')),
  academic_level VARCHAR(60),
  institution VARCHAR(160),
  is_active BOOLEAN NOT NULL DEFAULT TRUE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE student_profiles (
  user_id UUID PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
  academic_background TEXT,
  current_programme VARCHAR(160),
  notes TEXT,
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE teacher_assignments (
  teacher_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  student_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  assigned_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  PRIMARY KEY (teacher_id, student_id)
);

CREATE TABLE audit_logs (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  actor_id UUID REFERENCES users(id) ON DELETE SET NULL,
  action VARCHAR(120) NOT NULL,
  entity_type VARCHAR(60),
  entity_id UUID,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ============ CONTENT BANK (admin-managed) ============
CREATE TABLE topics (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  name VARCHAR(120) NOT NULL UNIQUE,
  description TEXT,
  sort_order INT NOT NULL DEFAULT 0
);

CREATE TABLE concepts (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  topic_id UUID NOT NULL REFERENCES topics(id) ON DELETE CASCADE,
  name VARCHAR(160) NOT NULL,
  description TEXT,
  UNIQUE (topic_id, name)
);

CREATE TABLE concept_prerequisites (
  concept_id UUID NOT NULL REFERENCES concepts(id) ON DELETE CASCADE,
  prerequisite_concept_id UUID NOT NULL REFERENCES concepts(id) ON DELETE CASCADE,
  PRIMARY KEY (concept_id, prerequisite_concept_id),
  CHECK (concept_id <> prerequisite_concept_id)
);

CREATE TABLE questions (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  question_text TEXT NOT NULL,
  class_level INT NOT NULL CHECK (class_level BETWEEN 8 AND 12),  -- target population: Class 8–12
  question_type VARCHAR(20) NOT NULL CHECK (question_type IN ('mcq','numeric','fluency')),
  options JSONB,                       -- for MCQ: ["A","B","C","D"]
  correct_answer TEXT NOT NULL,
  difficulty VARCHAR(10) NOT NULL DEFAULT 'medium' CHECK (difficulty IN ('easy','medium','hard')),
  error_category VARCHAR(80),          -- conceptual / procedural / computational
  is_timed_suitable BOOLEAN NOT NULL DEFAULT TRUE,
  is_active BOOLEAN NOT NULL DEFAULT TRUE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE question_concepts (
  question_id UUID NOT NULL REFERENCES questions(id) ON DELETE CASCADE,
  concept_id UUID NOT NULL REFERENCES concepts(id) ON DELETE CASCADE,
  PRIMARY KEY (question_id, concept_id)
);

CREATE TABLE questionnaire_items (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  item_text TEXT NOT NULL,
  scale_min INT NOT NULL DEFAULT 1,
  scale_max INT NOT NULL DEFAULT 5,
  is_reverse_scored BOOLEAN NOT NULL DEFAULT FALSE,
  sort_order INT NOT NULL DEFAULT 0,
  is_active BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE working_memory_tasks (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  task_type VARCHAR(20) NOT NULL CHECK (task_type IN ('digit_span','n_back')),
  config JSONB NOT NULL DEFAULT '{}',
  is_active BOOLEAN NOT NULL DEFAULT TRUE
);

-- ============ D2: ASSESSMENT ============
CREATE TABLE assessment_sessions (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  student_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  mode VARCHAR(20) NOT NULL CHECK (mode IN ('timed','untimed','mixed')),
  status VARCHAR(20) NOT NULL DEFAULT 'in_progress' CHECK (status IN ('in_progress','completed','abandoned')),
  webcam_consent BOOLEAN NOT NULL DEFAULT FALSE,
  started_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  completed_at TIMESTAMPTZ
);
CREATE INDEX idx_sessions_student ON assessment_sessions(student_id, started_at);

CREATE TABLE responses (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  session_id UUID NOT NULL REFERENCES assessment_sessions(id) ON DELETE CASCADE,
  question_id UUID NOT NULL REFERENCES questions(id),
  given_answer TEXT,
  is_correct BOOLEAN,
  response_time_ms INT,
  answer_changes INT NOT NULL DEFAULT 0,
  deletions INT NOT NULL DEFAULT 0,
  pause_ms INT,
  answered_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE (session_id, question_id)
);

CREATE TABLE questionnaire_responses (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  session_id UUID NOT NULL REFERENCES assessment_sessions(id) ON DELETE CASCADE,
  item_id UUID NOT NULL REFERENCES questionnaire_items(id),
  likert_value INT NOT NULL CHECK (likert_value BETWEEN 1 AND 5),
  UNIQUE (session_id, item_id)
);

CREATE TABLE working_memory_results (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  session_id UUID NOT NULL UNIQUE REFERENCES assessment_sessions(id) ON DELETE CASCADE,
  task_id UUID REFERENCES working_memory_tasks(id),
  max_span INT,
  correct_trials INT,
  total_trials INT,
  score NUMERIC(5,2),
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE behavioural_indicators (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  session_id UUID NOT NULL UNIQUE REFERENCES assessment_sessions(id) ON DELETE CASCADE,
  avg_response_time_ms INT,
  hesitation_count INT NOT NULL DEFAULT 0,
  answer_change_count INT NOT NULL DEFAULT 0,
  deletion_count INT NOT NULL DEFAULT 0,
  is_supplementary BOOLEAN NOT NULL DEFAULT TRUE,  -- never conclusive alone (report rule)
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE screening_results (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  session_id UUID NOT NULL UNIQUE REFERENCES assessment_sessions(id) ON DELETE CASCADE,
  questionnaire_score NUMERIC(5,2),
  diagnostic_score NUMERIC(5,2),
  fluency_score NUMERIC(5,2),
  timed_untimed_gap NUMERIC(5,2),       -- auxiliary evidence only
  working_memory_score NUMERIC(5,2),    -- separate construct, shown separately
  fused_level VARCHAR(10) CHECK (fused_level IN ('low','moderate','high')),
  method VARCHAR(60) NOT NULL DEFAULT 'rule_v1',  -- later: ml:<model>:<version>
  uncertainty_note TEXT,
  is_educational_only BOOLEAN NOT NULL DEFAULT TRUE, -- NOT a clinical diagnosis
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ============ D3: LEARNING PROFILE & RECOMMENDATION ============
CREATE TABLE gap_profiles (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  session_id UUID NOT NULL REFERENCES assessment_sessions(id) ON DELETE CASCADE,
  concept_id UUID NOT NULL REFERENCES concepts(id) ON DELETE CASCADE,
  score_percent NUMERIC(5,2) NOT NULL,
  evidence_count INT NOT NULL,
  min_evidence_required INT NOT NULL DEFAULT 3,
  status VARCHAR(20) NOT NULL CHECK (status IN ('strong','moderate','needs_practice','weak')),
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE (session_id, concept_id),
  CHECK (evidence_count >= min_evidence_required)  -- never judge a concept on too little evidence
);

CREATE TABLE learning_resources (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  title VARCHAR(240) NOT NULL,
  resource_type VARCHAR(20) NOT NULL CHECK (resource_type IN ('video','textbook','course','practice','revision','interactive')),
  url TEXT,
  cost_type VARCHAR(10) NOT NULL DEFAULT 'free' CHECK (cost_type IN ('free','paid')),
  difficulty VARCHAR(10) NOT NULL DEFAULT 'medium' CHECK (difficulty IN ('easy','medium','hard')),
  is_active BOOLEAN NOT NULL DEFAULT TRUE,
  last_reviewed_at DATE
);

CREATE TABLE resource_concepts (
  resource_id UUID NOT NULL REFERENCES learning_resources(id) ON DELETE CASCADE,
  concept_id UUID NOT NULL REFERENCES concepts(id) ON DELETE CASCADE,
  relevance NUMERIC(3,2) NOT NULL DEFAULT 1.00,
  PRIMARY KEY (resource_id, concept_id)
);

CREATE TABLE recommendations (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  student_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  session_id UUID NOT NULL REFERENCES assessment_sessions(id) ON DELETE CASCADE,
  concept_id UUID NOT NULL REFERENCES concepts(id) ON DELETE CASCADE,
  resource_id UUID REFERENCES learning_resources(id) ON DELETE SET NULL,
  reason TEXT NOT NULL,                 -- evidence text shown to student/teacher
  priority INT NOT NULL DEFAULT 1,
  status VARCHAR(20) NOT NULL DEFAULT 'pending' CHECK (status IN ('pending','viewed','completed','dismissed')),
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE university_courses (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  course_code VARCHAR(40) NOT NULL,
  title VARCHAR(200) NOT NULL,
  university VARCHAR(160),
  programme VARCHAR(160),
  UNIQUE (course_code, university, programme)
);

CREATE TABLE course_concept_mappings (
  course_id UUID NOT NULL REFERENCES university_courses(id) ON DELETE CASCADE,
  concept_id UUID NOT NULL REFERENCES concepts(id) ON DELETE CASCADE,
  is_foundational BOOLEAN NOT NULL DEFAULT FALSE,
  PRIMARY KEY (course_id, concept_id)
);

CREATE TABLE feedback (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  session_id UUID REFERENCES assessment_sessions(id) ON DELETE SET NULL,
  author_id UUID REFERENCES users(id) ON DELETE SET NULL,
  author_role VARCHAR(20) NOT NULL CHECK (author_role IN ('student','teacher','parent')),
  feedback_type VARCHAR(20) NOT NULL CHECK (feedback_type IN ('reflection','support','review')),
  content TEXT NOT NULL,
  is_context_only BOOLEAN NOT NULL DEFAULT TRUE, -- reflection is context, not direct anxiety evidence
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ============ D4: PROGRESS ============
CREATE TABLE progress_snapshots (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  student_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  session_id UUID NOT NULL UNIQUE REFERENCES assessment_sessions(id) ON DELETE CASCADE,
  sequence_no INT NOT NULL,
  overall_score NUMERIC(5,2),
  anxiety_level VARCHAR(10) CHECK (anxiety_level IN ('low','moderate','high')),
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE (student_id, sequence_no)
);
CREATE INDEX idx_progress_student ON progress_snapshots(student_id, sequence_no);

CREATE TABLE data_deletion_requests (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  student_id UUID UNIQUE REFERENCES users(id) ON DELETE SET NULL,
  status VARCHAR(20) NOT NULL DEFAULT 'pending',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  processed_at TIMESTAMPTZ,
  processed_by UUID REFERENCES users(id) ON DELETE SET NULL
);
CREATE INDEX idx_data_deletion_requests_student ON data_deletion_requests(student_id);
