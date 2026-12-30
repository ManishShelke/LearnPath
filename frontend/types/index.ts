export interface User {
  id: number;
  name: string;
  email: string;
  role: "student" | "educator" | "admin";
  is_active: boolean;
  created_at: string;
}

export interface StudentProfile {
  id: number;
  user_id: number;
  name: string;
  email: string;
  role: string;
  education_level?: string | null;
  course?: string | null;
  semester?: string | null;
  institution?: string | null;
  preferred_language: string;
  subjects_of_interest: string[];
  learning_goals: string[];
  daily_study_minutes: number;
  weekly_availability_hours: number;
  weekly_availability: Record<string, unknown>;
  target_completion_date?: string | null;
  preferred_formats: string[];
  difficulty_preference: "beginner" | "intermediate" | "advanced" | "adaptive";
  onboarding_completed: boolean;
  study_streak_days: number;
  last_study_date?: string | null;
}

export interface SubjectItem {
  id: number;
  name: string;
  slug: string;
  description: string;
  category: string;
  icon: string;
  is_custom: boolean;
  course_count: number;
  topic_count: number;
}

export interface TopicItem {
  id: number;
  course_id: number;
  parent_topic_id?: number | null;
  title: string;
  description: string;
  order_index: number;
  difficulty: string;
  estimated_minutes: number;
  prerequisite_data: string[];
  learning_objectives: string[];
  keywords: string[];
  summary_notes: string;
  mastery_score?: number | null;
  mastery_status?: string | null;
  confidence_level?: string | null;
}

export interface CourseItem {
  id: number;
  subject_id: number;
  subject_name: string;
  title: string;
  description: string;
  difficulty: string;
  estimated_hours: number;
  is_published: boolean;
  enrolled: boolean;
  topic_count: number;
  topics: TopicItem[];
}

export interface ResourceItem {
  id: number;
  topic_id?: number | null;
  subject_id?: number | null;
  title: string;
  description: string;
  resource_type: string;
  source_url: string;
  source_name: string;
  author?: string | null;
  difficulty: string;
  language: string;
  estimated_minutes?: number | null;
  is_free: boolean;
  publication_date?: string | null;
  verification_status: string;
  quality_score: number;
  content_snippet: string;
  retrieved_at: string;
  is_saved: boolean;
  rank_score?: number | null;
  rank_reason?: string | null;
}

export interface RecommendationItem {
  id: number;
  topic_id?: number | null;
  material_id?: number | null;
  title: string;
  subject_name: string;
  difficulty: string;
  estimated_minutes: number;
  score: number;
  score_breakdown: Record<string, unknown>;
  reason: string;
  status: string;
  material_url?: string | null;
  material_type?: string | null;
}

export interface UploadedDoc {
  id: number;
  filename: string;
  mime_type: string;
  file_size_bytes: number;
  file_ext: string;
  page_count?: number | null;
  doc_kind: string;
  status: string;
  error_message: string;
  doc_metadata: Record<string, unknown>;
  chunk_count: number;
  uploaded_at: string;
}

export interface SourceReference {
  index: number;
  document_id: number;
  document_name: string;
  page_number?: number | null;
  section_title?: string | null;
  relevance_score: number;
  excerpt: string;
}

export interface TutorMessage {
  id: number;
  role: "user" | "assistant";
  content: string;
  mode: string;
  source_references: SourceReference[];
  knowledge_basis: string;
  suggested_followups: string[];
  created_at: string;
}

export interface TutorConversation {
  id: number;
  title: string;
  mode: string;
  document_ids: number[];
  topic_id?: number | null;
  created_at: string;
  updated_at: string;
  message_count: number;
  messages: TutorMessage[];
}

export interface QuizQuestion {
  id: number;
  topic_id?: number | null;
  topic_title: string;
  order_index: number;
  question_type: string;
  question_text: string;
  options?: string[] | null;
  learning_objective: string;
  difficulty: string;
  flagged_for_review: boolean;
}

export interface QuizQuestionResult extends QuizQuestion {
  correct_answer: string;
  explanation: string;
  source_reference?: Record<string, unknown> | null;
  user_answer: string;
  is_correct: boolean | null;
  score: number;
  feedback: string;
  needs_manual_review: boolean;
}

export interface QuizSummary {
  id: number;
  course_id?: number | null;
  topic_id?: number | null;
  title: string;
  assessment_type: string;
  difficulty: string;
  total_questions: number;
  time_limit_minutes?: number | null;
  status: string;
  score_percent?: number | null;
  correct_count?: number | null;
  feedback_summary?: string | null;
  started_at: string;
  submitted_at?: string | null;
  questions: QuizQuestion[];
}

export interface QuizResults {
  id: number;
  title: string;
  assessment_type: string;
  difficulty: string;
  status: string;
  total_questions: number;
  correct_count: number;
  score_percent: number;
  feedback_summary?: string | null;
  submitted_at?: string | null;
  questions: QuizQuestionResult[];
}

export interface TaskItem {
  id: number;
  learning_path_id?: number | null;
  topic_id?: number | null;
  topic_title: string;
  title: string;
  description: string;
  task_type: string;
  stage_title?: string | null;
  estimated_minutes: number;
  priority: number;
  scheduled_at?: string | null;
  completed_at?: string | null;
  status: "pending" | "in_progress" | "completed" | "skipped";
  notes: string;
}

export interface LearningPathItem {
  id: number;
  course_id?: number | null;
  title: string;
  goal: string;
  target_completion_date?: string | null;
  weekly_hours: number;
  roadmap_data: {
    stages?: Array<{
      title: string;
      items: Array<{
        topic_id: number | null;
        title: string;
        difficulty: string;
        estimated_minutes: number;
        prerequisites: string[];
        mastery_status: string;
        mastery_score: number | null;
        priority_note: string;
        resources: Array<{ id: number; title: string; url: string; type: string }>;
        learning_objectives: string[];
      }>;
    }>;
    milestones?: string[];
    total_estimated_minutes?: number;
    daily_cap_minutes?: number;
    note?: string;
  };
  status: string;
  progress_percent: number;
  created_at: string;
  updated_at: string;
  tasks: TaskItem[];
}

export interface RevisionItem {
  id: number;
  topic_id: number;
  topic_title: string;
  subject_name: string;
  next_review_at: string;
  repetition_count: number;
  review_interval_days: number;
  ease_factor: number;
  last_result?: string | null;
  flashcard_front: string;
  flashcard_back: string;
  missed_question_hint: string;
  status: string;
  is_due: boolean;
}

export interface NotificationItem {
  id: number;
  title: string;
  message: string;
  category: string;
  link_url?: string | null;
  is_read: boolean;
  created_at: string;
}

export interface StudyNoteItem {
  id: number;
  subject_id?: number | null;
  topic_id?: number | null;
  title: string;
  content: string;
  created_at: string;
  updated_at: string;
}

export interface PerformanceOverview {
  overall_progress: number;
  quiz_average: number;
  assessments_completed: number;
  assessed_topics_count: number;
  total_topics_count: number;
  completed_tasks_count: number;
  total_tasks_count: number;
  due_revisions_count: number;
  consistency_days_30d: number;
  disclaimer: string;
  subject_breakdown: Array<{
    subject_id: number;
    subject_name: string;
    average_mastery: number;
    assessed_topics: number;
    total_topics: number;
    strong_topics: number;
    weak_topics: number;
  }>;
  topic_mastery: Array<{
    topic_id: number;
    topic_title: string;
    course_title: string;
    subject_name: string;
    difficulty: string;
    mastery_score: number | null;
    status_label: string;
    confidence_level: string;
    evidence_count: number;
    repeated_mistake_count: number;
    last_assessed_at: string | null;
  }>;
  strongest_concepts: Array<{
    topic_id: number;
    topic_title: string;
    subject_name: string;
    mastery_score: number | null;
    evidence_count: number;
  }>;
  weakest_concepts: Array<{
    topic_id: number;
    topic_title: string;
    subject_name: string;
    mastery_score: number | null;
    confidence_level: string;
    evidence_count: number;
  }>;
  frequently_missed_topics: Array<{
    topic_id: number;
    topic_title: string;
    subject_name: string;
    repeated_mistake_count: number;
  }>;
  completion_distribution: Array<{ name: string; value: number }>;
  history: Array<{
    assessment_id: number;
    title: string;
    assessment_type: string;
    difficulty: string;
    score_percent: number;
    total_questions: number;
    correct_count: number;
    submitted_at: string | null;
  }>;
  insights: string[];
}
