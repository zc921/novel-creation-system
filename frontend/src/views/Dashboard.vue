<template>
  <div class="dashboard">
    <div class="page-header">
      <h2>我的项目</h2>
      <el-button type="primary" :icon="Plus" @click="showCreateDialog = true">
        新建项目
      </el-button>
    </div>

    <!-- Project list -->
    <el-row :gutter="20">
      <el-col
        v-for="project in projects"
        :key="project.id"
        :xs="24"
        :sm="12"
        :md="8"
        :lg="6"
      >
        <el-card
          shadow="hover"
          class="project-card"
          @click="router.push(`/projects/${project.id}`)"
        >
          <div class="project-info">
            <h3 class="project-name">{{ project.title }}</h3>
            <el-tag :type="statusTagType(project.status)" size="small">
              {{ statusLabel(project.status) }}
            </el-tag>
          </div>
          <p class="project-desc">{{ project.description || '暂无描述' }}</p>
          <div class="project-meta">
            <span v-if="project.genre">
              <el-icon><Collection /></el-icon>
              {{ project.genre }}
            </span>
            <span>
              <el-icon><Clock /></el-icon>
              {{ formatDate(project.updated_at) }}
            </span>
          </div>
        </el-card>
      </el-col>

      <!-- Empty state -->
      <el-col v-if="!loading && projects.length === 0" :span="24">
        <el-empty description="还没有项目，点击上方按钮创建一个吧">
          <el-button type="primary" @click="showCreateDialog = true">新建项目</el-button>
        </el-empty>
      </el-col>
    </el-row>

    <!-- Create project dialog -->
    <el-dialog v-model="showCreateDialog" title="新建项目" width="560px" destroy-on-close>
      <el-form
        ref="createFormRef"
        :model="createForm"
        :rules="createRules"
        label-width="80px"
      >
        <el-form-item label="项目名称" prop="title">
          <el-input v-model="createForm.title" placeholder="请输入项目名称" />
        </el-form-item>
        <el-form-item label="类型" prop="genre">
          <el-select v-model="createForm.genre" placeholder="选择小说类型" clearable>
            <el-option label="玄幻" value="fantasy" />
            <el-option label="仙侠" value="xianxia" />
            <el-option label="都市" value="urban" />
            <el-option label="历史" value="historical" />
            <el-option label="科幻" value="scifi" />
            <el-option label="悬疑" value="mystery" />
            <el-option label="言情" value="romance" />
            <el-option label="其他" value="other" />
          </el-select>
        </el-form-item>
        <el-form-item label="简介">
          <el-input
            v-model="createForm.description"
            type="textarea"
            :rows="3"
            placeholder="请输入项目简介"
          />
        </el-form-item>
        <el-form-item label="目标平台">
          <el-input v-model="createForm.target_platform" placeholder="如：起点、番茄、知乎等" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showCreateDialog = false">取消</el-button>
        <el-button type="primary" :loading="creating" @click="handleCreate">
          创建
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { Plus, Collection, Clock } from '@element-plus/icons-vue'
import { getProjects, createProject } from '@/api/project'
import type { Project } from '@/types/api'
import { ElMessage } from 'element-plus'
import type { FormInstance, FormRules } from 'element-plus'

const router = useRouter()

const loading = ref(false)
const projects = ref<Project[]>([])

const showCreateDialog = ref(false)
const creating = ref(false)
const createFormRef = ref<FormInstance>()

const createForm = reactive({
  title: '',
  description: '',
  genre: 'fantasy',
  target_platform: '',
})

const createRules: FormRules = {
  title: [{ required: true, message: '请输入项目名称', trigger: 'blur' }],
}

function statusTagType(status: string) {
  const map: Record<string, string> = {
    draft: 'info',
    planning: 'warning',
    writing: '',
    reviewing: 'warning',
    completed: 'success',
    archived: 'info',
  }
  return (map[status] || 'info') as '' | 'success' | 'warning' | 'info' | 'danger'
}

function statusLabel(status: string) {
  const map: Record<string, string> = {
    draft: '草稿',
    planning: '策划中',
    writing: '创作中',
    reviewing: '审核中',
    completed: '已完成',
    archived: '已归档',
  }
  return map[status] || status
}

function formatDate(dateStr: string) {
  if (!dateStr) return ''
  return new Date(dateStr).toLocaleDateString('zh-CN')
}

async function fetchProjects() {
  loading.value = true
  try {
    const res = await getProjects()
    // Backend returns { data: [...] } flat array
    projects.value = (res as any).data || []
  } catch {
    // Error handled by interceptor
  } finally {
    loading.value = false
  }
}

async function handleCreate() {
  if (!createFormRef.value) return
  await createFormRef.value.validate(async (valid) => {
    if (!valid) return
    creating.value = true
    try {
      await createProject(createForm)
      ElMessage.success('项目创建成功')
      showCreateDialog.value = false
      Object.assign(createForm, { title: '', description: '', genre: 'fantasy', target_platform: '' })
      await fetchProjects()
    } catch {
      // Error handled by interceptor
    } finally {
      creating.value = false
    }
  })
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

.page-header h2 {
  margin: 0;
  font-size: 20px;
  color: #303133;
}

.project-card {
  margin-bottom: 20px;
  cursor: pointer;
  transition: transform 0.2s;
  border-radius: 8px;
}

.project-card:hover {
  transform: translateY(-2px);
}

.project-info {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}

.project-name {
  margin: 0;
  font-size: 16px;
  color: #303133;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.project-desc {
  color: #909399;
  font-size: 13px;
  line-height: 1.5;
  margin: 0 0 12px;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.project-meta {
  display: flex;
  gap: 16px;
  color: #909399;
  font-size: 12px;
}

.project-meta span {
  display: flex;
  align-items: center;
  gap: 4px;
}
</style>
