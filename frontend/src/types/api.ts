/** Generic API response wrapper */
export interface BaseResponse<T = unknown> {
  code: number
  message: string
  data: T
  request_id?: string
  timestamp?: string
}

/** Alias used by views */
export type BaseApiResponse<T = unknown> = BaseResponse<T>

/** User info */
export interface User {
  id: string
  username: string
  email: string
  role: string
  is_active: boolean
  created_at: string
  updated_at: string
}

/** Login request */
export interface LoginRequest {
  username: string
  password: string
}

/** Register request */
export interface RegisterRequest {
  username: string
  email: string
  password: string
}

/** Auth token response */
export interface TokenResponse {
  access_token: string
  token_type: string
}

/** Novel project */
export interface Project {
  id: string
  title: string
  description: string
  genre: string
  target_platform: string
  status: string
  created_at: string
  updated_at: string
}

/** Volume within a project */
export interface Volume {
  id: string
  volume_number: number
  title: string
  summary: string
}

/** Chapter within a volume */
export interface Chapter {
  id: string
  chapter_number: number
  title: string
  summary: string
  final_content: string
  word_count: number
  status: string
  review_result: Record<string, unknown>
}

/** Script (screenplay adaptation) */
export interface Script {
  id: string
  format_type: string
  scene_list: unknown[]
  timeline: Record<string, unknown>
  character_adaptation: Record<string, unknown>
  scene_adaptation: Record<string, unknown>
  created_at: string
}

/** Workflow run record */
export interface WorkflowRun {
  id: string
  workflow_id: string
  project_id: string
  status: string
  current_step: string
  progress: number
  error_message: string
  created_at: string
  updated_at: string
}

/** Agent info returned by the system */
export interface AgentInfo {
  agent_id: string
  agent_name: string
  status: string
}

/** Create project request */
export interface ProjectRequest {
  title: string
  description?: string
  genre?: string
  target_platform?: string
}

/** Create volume request */
export interface VolumeRequest {
  volume_number: number
  title: string
  summary?: string
}

/** Create chapter request */
export interface ChapterRequest {
  chapter_number: number
  title: string
  summary?: string
}

/** Workflow start request */
export interface WorkflowRequest {
  custom_prompt?: string
  writer_prompt?: string
  humanizer_prompt?: string
  script_format?: string
  quality_threshold?: number
  max_quality_retry?: number
  enable_memory_tracking?: boolean
  enable_quality_audit?: boolean
  config?: Record<string, unknown>
}

/** Chat message for agent interaction */
export interface ChatMessage {
  role: 'user' | 'assistant' | 'system'
  content: string
  timestamp: string
}
