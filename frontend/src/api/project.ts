import client from './client'
import type {
  BaseApiResponse,
  Project,
  ProjectRequest,
  Volume,
  VolumeRequest,
  Chapter,
  ChapterRequest,
  WorkflowRun,
  WorkflowRequest,
  AgentInfo,
} from '@/types/api'

/* ---- Projects ---- */
export function getProjects(params?: { page?: number; page_size?: number }) {
  return client.get('/projects', { params }) as unknown as Promise<BaseApiResponse<Project[]>>
}

export function getProject(id: string) {
  return client.get(`/projects/${id}`) as unknown as Promise<BaseApiResponse<Project>>
}

export function createProject(data: ProjectRequest) {
  return client.post('/projects', data) as unknown as Promise<BaseApiResponse<Project>>
}

export function updateProject(id: string, data: Partial<ProjectRequest>) {
  return client.put(`/projects/${id}`, data) as unknown as Promise<BaseApiResponse<null>>
}

export function deleteProject(id: string) {
  return client.delete(`/projects/${id}`) as unknown as Promise<BaseApiResponse<null>>
}

/* ---- Volumes ---- */
export function getVolumes(projectId: string) {
  return client.get(`/projects/${projectId}/volumes`) as unknown as Promise<BaseApiResponse<Volume[]>>
}

export function createVolume(projectId: string, data: VolumeRequest) {
  return client.post(`/projects/${projectId}/volumes`, data) as unknown as Promise<BaseApiResponse<Volume>>
}

export function updateVolume(projectId: string, volumeId: string, data: Partial<VolumeRequest>) {
  return client.put(`/projects/${projectId}/volumes/${volumeId}`, data) as unknown as Promise<BaseApiResponse<null>>
}

export function deleteVolume(projectId: string, volumeId: string) {
  return client.delete(`/projects/${projectId}/volumes/${volumeId}`) as unknown as Promise<BaseApiResponse<null>>
}

/* ---- Chapters ---- */
export function getChapters(projectId: string) {
  return client.get(`/projects/${projectId}/chapters`) as unknown as Promise<BaseApiResponse<Chapter[]>>
}

export function getChapter(projectId: string, chapterId: string) {
  return client.get(`/projects/${projectId}/chapters/${chapterId}`) as unknown as Promise<BaseApiResponse<Chapter>>
}

export function createChapter(projectId: string, volumeId: string, data: ChapterRequest) {
  return client.post(`/projects/${projectId}/volumes/${volumeId}/chapters`, data) as unknown as Promise<BaseApiResponse<Chapter>>
}

export function updateChapter(projectId: string, chapterId: string, data: Partial<ChapterRequest>) {
  return client.put(`/projects/${projectId}/chapters/${chapterId}`, data) as unknown as Promise<BaseApiResponse<null>>
}

export function deleteChapter(projectId: string, volumeId: string, chapterId: string) {
  return client.delete(`/projects/${projectId}/volumes/${volumeId}/chapters/${chapterId}`) as unknown as Promise<BaseApiResponse<null>>
}

/* ---- Workflows ---- */
export function startWorkflow(projectId: string, data: WorkflowRequest) {
  return client.post(`/workflows/start?project_id=${projectId}`, data) as unknown as Promise<BaseApiResponse<WorkflowRun>>
}

export function getWorkflowRuns(projectId: string) {
  return client.get(`/workflows/list/${projectId}`) as unknown as Promise<BaseApiResponse<WorkflowRun[]>>
}

export function getWorkflowStatus(runId: string) {
  return client.get(`/workflows/${runId}/status`) as unknown as Promise<BaseApiResponse<WorkflowRun>>
}

export function cancelWorkflow(runId: string) {
  return client.post(`/workflows/${runId}/cancel`) as unknown as Promise<BaseApiResponse<null>>
}

export function resumeWorkflow(runId: string) {
  return client.post(`/workflows/${runId}/resume`) as unknown as Promise<BaseApiResponse<null>>
}

/* ---- Agents ---- */
export function getAgents() {
  return client.get('/agents') as unknown as Promise<BaseApiResponse<AgentInfo[]>>
}

export function executeAgent(agentId: string, data: { project_id: string; custom_prompt?: string; parameters?: Record<string, unknown> }) {
  return client.post(`/agents/${agentId}/execute`, data) as unknown as Promise<BaseApiResponse<AgentInfo>>
}
