<template>
  <div class="workflow-page">
    <div class="page-header">
      <h2>工作流管理</h2>
      <el-button type="primary" :icon="Plus" @click="showStartDialog = true">
        启动工作流
      </el-button>
    </div>

    <!-- Project selector -->
    <el-card shadow="never" class="selector-card">
      <el-select v-model="selectedProjectId" placeholder="选择项目查看工作流" clearable @change="fetchRuns" style="width: 300px">
        <el-option v-for="p in projects" :key="p.id" :label="p.title" :value="p.id" />
      </el-select>
    </el-card>

    <!-- Workflow runs table -->
    <el-card shadow="never">
      <el-table :data="runs" v-loading="loading" stripe>
        <el-table-column prop="workflow_id" label="ID" width="120">
          <template #default="{ row }">
            {{ (row.workflow_id || row.id || '').substring(0, 8) }}...
          </template>
        </el-table-column>
        <el-table-column prop="status" label="状态" width="120">
          <template #default="{ row }">
            <el-tag :type="runStatusType(row.status)" size="small">
              {{ runStatusLabel(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="current_step" label="当前步骤" width="150" />
        <el-table-column prop="progress" label="进度" width="150">
          <template #default="{ row }">
            <el-progress :percentage="Math.round((row.progress || 0) * 100)" :stroke-width="10" />
          </template>
        </el-table-column>
        <el-table-column prop="error_message" label="错误信息" show-overflow-tooltip>
          <template #default="{ row }">
            {{ row.error_message || '-' }}
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="创建时间" width="180">
          <template #default="{ row }">
            {{ formatDate(row.created_at) }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="150">
          <template #default="{ row }">
            <el-button link type="primary" size="small" @click="viewDetail(row)">详情</el-button>
            <el-button v-if="row.status === 'running'" link type="danger" size="small" @click="handleCancel(row)">取消</el-button>
            <el-button v-if="row.status === 'failed' || row.status === 'checkpoint'" link type="warning" size="small" @click="handleResume(row)">恢复</el-button>
          </template>
        </el-table-column>
      </el-table>

      <el-empty v-if="!loading && runs.length === 0" description="暂无工作流记录" />
    </el-card>

    <!-- Start workflow dialog -->
    <el-dialog v-model="showStartDialog" title="启动创作工作流" width="600px" destroy-on-close>
      <el-form ref="formRef" :model="startForm" :rules="startRules" label-width="120px">
        <el-form-item label="选择项目" prop="project_id">
          <el-select v-model="startForm.project_id" placeholder="选择项目" style="width: 100%">
            <el-option v-for="p in projects" :key="p.id" :label="p.title" :value="p.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="创作指令">
          <el-input v-model="startForm.custom_prompt" type="textarea" :rows="3" placeholder="描述你的创作需求，如：请创作一部玄幻小说" />
        </el-form-item>
        <el-form-item label="写作风格">
          <el-input v-model="startForm.writer_prompt" placeholder="如：concise、flowery、humorous、serious、suspense" />
        </el-form-item>
        <el-form-item label="润色风格">
          <el-input v-model="startForm.humanizer_prompt" placeholder="如：light、medium、deep" />
        </el-form-item>
        <el-form-item label="剧本格式">
          <el-select v-model="startForm.script_format" style="width: 100%">
            <el-option label="网剧" value="web_drama" />
            <el-option label="电视剧" value="tv_drama" />
            <el-option label="短剧" value="short_drama" />
          </el-select>
        </el-form-item>
        <el-form-item label="质量阈值">
          <el-slider v-model="startForm.quality_threshold" :min="0" :max="100" show-input />
        </el-form-item>
        <el-form-item label="启用记忆追踪">
          <el-switch v-model="startForm.enable_memory_tracking" />
        </el-form-item>
        <el-form-item label="启用质量审计">
          <el-switch v-model="startForm.enable_quality_audit" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showStartDialog = false">取消</el-button>
        <el-button type="primary" :loading="starting" @click="handleStart">启动</el-button>
      </template>
    </el-dialog>

    <!-- Detail dialog -->
    <el-dialog v-model="showDetailDialog" title="工作流详情" width="600px">
      <el-descriptions v-if="selectedRun" :column="1" border>
        <el-descriptions-item label="ID">{{ selectedRun.workflow_id || selectedRun.id }}</el-descriptions-item>
        <el-descriptions-item label="状态">
          <el-tag :type="runStatusType(selectedRun.status)" size="small">{{ runStatusLabel(selectedRun.status) }}</el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="当前步骤">{{ selectedRun.current_step || '-' }}</el-descriptions-item>
        <el-descriptions-item label="进度">{{ Math.round((selectedRun.progress || 0) * 100) }}%</el-descriptions-item>
        <el-descriptions-item label="错误信息">{{ selectedRun.error_message || '无' }}</el-descriptions-item>
        <el-descriptions-item label="创建时间">{{ formatDate(selectedRun.created_at) }}</el-descriptions-item>
      </el-descriptions>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { Plus } from '@element-plus/icons-vue'
import { startWorkflow, getWorkflowRuns, getWorkflowStatus, cancelWorkflow, resumeWorkflow, getProjects } from '@/api/project'
import type { Project, WorkflowRun } from '@/types/api'
import { ElMessage } from 'element-plus'
import type { FormInstance, FormRules } from 'element-plus'

const loading = ref(false)
const starting = ref(false)
const runs = ref<WorkflowRun[]>([])
const projects = ref<Project[]>([])
const selectedProjectId = ref('')

// Start dialog
const showStartDialog = ref(false)
const formRef = ref<FormInstance>()
const startForm = reactive({
  project_id: '',
  custom_prompt: '',
  writer_prompt: '',
  humanizer_prompt: '',
  script_format: 'web_drama',
  quality_threshold: 70,
  enable_memory_tracking: true,
  enable_quality_audit: true,
})
const startRules: FormRules = {
  project_id: [{ required: true, message: '请选择项目', trigger: 'change' }],
}

// Detail dialog
const showDetailDialog = ref(false)
const selectedRun = ref<WorkflowRun | null>(null)

function runStatusType(status: string) {
  const map: Record<string, string> = {
    pending: 'info', running: 'warning', completed: 'success', failed: 'danger',
    cancelled: 'info', checkpoint: 'warning', paused: 'info',
  }
  return (map[status] || 'info') as '' | 'success' | 'warning' | 'info' | 'danger'
}

function runStatusLabel(status: string) {
  const map: Record<string, string> = {
    pending: '等待中', running: '运行中', completed: '已完成', failed: '失败',
    cancelled: '已取消', checkpoint: '检查点', paused: '已暂停',
  }
  return map[status] || status
}

function formatDate(dateStr: string) {
  if (!dateStr) return '-'
  return new Date(dateStr).toLocaleString('zh-CN')
}

async function fetchProjects() {
  try {
    const res = await getProjects()
    projects.value = (res as any).data || []
  } catch {}
}

async function fetchRuns() {
  if (!selectedProjectId.value) { runs.value = []; return }
  loading.value = true
  try {
    const res = await getWorkflowRuns(selectedProjectId.value)
    runs.value = (res as any).data || []
  } catch {
    runs.value = []
  } finally {
    loading.value = false
  }
}

async function handleStart() {
  if (!formRef.value) return
  await formRef.value.validate(async (valid) => {
    if (!valid) return
    starting.value = true
    try {
      await startWorkflow(startForm.project_id, {
        custom_prompt: startForm.custom_prompt,
        writer_prompt: startForm.writer_prompt,
        humanizer_prompt: startForm.humanizer_prompt,
        script_format: startForm.script_format,
        quality_threshold: startForm.quality_threshold,
        enable_memory_tracking: startForm.enable_memory_tracking,
        enable_quality_audit: startForm.enable_quality_audit,
      })
      ElMessage.success('工作流已启动')
      showStartDialog.value = false
      selectedProjectId.value = startForm.project_id
      await fetchRuns()
    } catch {} finally {
      starting.value = false
    }
  })
}

async function handleCancel(run: WorkflowRun) {
  try {
    await cancelWorkflow(run.workflow_id || run.id)
    ElMessage.success('工作流已取消')
    await fetchRuns()
  } catch {}
}

async function handleResume(run: WorkflowRun) {
  try {
    await resumeWorkflow(run.workflow_id || run.id)
    ElMessage.success('工作流恢复已启动')
    await fetchRuns()
  } catch {}
}

async function viewDetail(run: WorkflowRun) {
  try {
    const res = await getWorkflowStatus(run.workflow_id || run.id)
    selectedRun.value = (res as any).data || run
    showDetailDialog.value = true
  } catch {
    selectedRun.value = run
    showDetailDialog.value = true
  }
}

onMounted(() => {
  fetchProjects()
})
</script>

<style scoped>
.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}
.page-header h2 { margin: 0; font-size: 20px; color: #303133; }
.selector-card { margin-bottom: 16px; }
</style>
