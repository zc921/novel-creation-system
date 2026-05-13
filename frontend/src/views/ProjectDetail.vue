<template>
  <div v-loading="loading" class="project-detail">
    <!-- Project header -->
    <div class="detail-header">
      <div class="header-left">
        <el-page-header @back="router.push('/dashboard')">
          <template #content>
            <span class="page-title">{{ project?.name || '项目详情' }}</span>
          </template>
        </el-page-header>
      </div>
      <div class="header-right">
        <el-button @click="showEditDialog = true">编辑项目</el-button>
        <el-button type="danger" plain @click="handleDelete">删除项目</el-button>
      </div>
    </div>

    <!-- Project info -->
    <el-card v-if="project" class="info-card" shadow="never">
      <el-descriptions :column="2" border>
        <el-descriptions-item label="类型">{{ project.genre || '-' }}</el-descriptions-item>
        <el-descriptions-item label="状态">
          <el-tag :type="statusTagType(project.status)" size="small">
            {{ statusLabel(project.status) }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="简介" :span="2">
          {{ project.description || '-' }}
        </el-descriptions-item>
        <el-descriptions-item label="世界观" :span="2">
          {{ project.setting || '-' }}
        </el-descriptions-item>
        <el-descriptions-item label="风格指南" :span="2">
          {{ project.style_guide || '-' }}
        </el-descriptions-item>
      </el-descriptions>
    </el-card>

    <!-- Volumes & chapters -->
    <div class="volumes-section">
      <div class="section-header">
        <h3>卷目录</h3>
        <el-button type="primary" size="small" :icon="Plus" @click="showVolumeDialog = true">
          新增卷
        </el-button>
      </div>

      <el-collapse v-model="activeVolumes" accordion>
        <el-collapse-item
          v-for="volume in project?.volumes || []"
          :key="volume.id"
          :name="volume.id"
        >
          <template #title>
            <div class="volume-title">
              <span class="volume-name">{{ volume.title }}</span>
              <span class="volume-desc">{{ volume.description }}</span>
            </div>
          </template>

          <div class="volume-actions">
            <el-button size="small" @click.stop="editVolume(volume)">编辑</el-button>
            <el-button
              size="small"
              type="danger"
              plain
              @click.stop="handleDeleteVolume(volume.id)"
            >
              删除
            </el-button>
            <el-button
              size="small"
              type="primary"
              plain
              @click.stop="openAddChapter(volume.id)"
            >
              新增章节
            </el-button>
          </div>

          <!-- Chapter list -->
          <el-table
            :data="volume.chapters || []"
            stripe
            size="small"
            class="chapter-table"
          >
            <el-table-column prop="sort_order" label="序号" width="60" />
            <el-table-column prop="title" label="章节标题" />
            <el-table-column prop="word_count" label="字数" width="80">
              <template #default="{ row }">
                {{ row.word_count || 0 }}
              </template>
            </el-table-column>
            <el-table-column prop="status" label="状态" width="100">
              <template #default="{ row }">
                <el-tag :type="chapterStatusType(row.status)" size="small">
                  {{ chapterStatusLabel(row.status) }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column label="操作" width="180">
              <template #default="{ row }">
                <el-button
                  link
                  type="primary"
                  size="small"
                  @click="goToEditor(volume.id, row.id)"
                >
                  编辑
                </el-button>
                <el-button
                  link
                  type="danger"
                  size="small"
                  @click="handleDeleteChapter(volume.id, row.id)"
                >
                  删除
                </el-button>
              </template>
            </el-table-column>
          </el-table>
        </el-collapse-item>
      </el-collapse>

      <el-empty
        v-if="project && (!project.volumes || project.volumes.length === 0)"
        description="暂无卷，请先创建"
      />
    </div>

    <!-- Create volume dialog -->
    <el-dialog
      v-model="showVolumeDialog"
      :title="editingVolume ? '编辑卷' : '新增卷'"
      width="480px"
      destroy-on-close
    >
      <el-form ref="volumeFormRef" :model="volumeForm" :rules="volumeRules" label-width="80px">
        <el-form-item label="卷标题" prop="title">
          <el-input v-model="volumeForm.title" placeholder="请输入卷标题" />
        </el-form-item>
        <el-form-item label="简介">
          <el-input
            v-model="volumeForm.description"
            type="textarea"
            :rows="3"
            placeholder="卷简介"
          />
        </el-form-item>
        <el-form-item label="排序">
          <el-input-number v-model="volumeForm.sort_order" :min="0" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showVolumeDialog = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="handleSaveVolume">
          {{ editingVolume ? '保存' : '创建' }}
        </el-button>
      </template>
    </el-dialog>

    <!-- Add chapter dialog -->
    <el-dialog v-model="showChapterDialog" title="新增章节" width="480px" destroy-on-close>
      <el-form
        ref="chapterFormRef"
        :model="chapterForm"
        :rules="chapterRules"
        label-width="80px"
      >
        <el-form-item label="章节标题" prop="title">
          <el-input v-model="chapterForm.title" placeholder="请输入章节标题" />
        </el-form-item>
        <el-form-item label="概要">
          <el-input
            v-model="chapterForm.summary"
            type="textarea"
            :rows="3"
            placeholder="章节概要"
          />
        </el-form-item>
        <el-form-item label="排序">
          <el-input-number v-model="chapterForm.sort_order" :min="0" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showChapterDialog = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="handleCreateChapter">
          创建
        </el-button>
      </template>
    </el-dialog>

    <!-- Edit project dialog -->
    <el-dialog v-model="showEditDialog" title="编辑项目" width="560px" destroy-on-close>
      <el-form
        ref="editFormRef"
        :model="editForm"
        :rules="editRules"
        label-width="80px"
      >
        <el-form-item label="项目名称" prop="name">
          <el-input v-model="editForm.name" />
        </el-form-item>
        <el-form-item label="类型">
          <el-select v-model="editForm.genre" placeholder="选择小说类型" clearable>
            <el-option label="玄幻" value="玄幻" />
            <el-option label="仙侠" value="仙侠" />
            <el-option label="都市" value="都市" />
            <el-option label="历史" value="历史" />
            <el-option label="科幻" value="科幻" />
            <el-option label="悬疑" value="悬疑" />
            <el-option label="言情" value="言情" />
            <el-option label="其他" value="其他" />
          </el-select>
        </el-form-item>
        <el-form-item label="简介">
          <el-input v-model="editForm.description" type="textarea" :rows="3" />
        </el-form-item>
        <el-form-item label="世界观">
          <el-input v-model="editForm.setting" type="textarea" :rows="3" />
        </el-form-item>
        <el-form-item label="风格指南">
          <el-input v-model="editForm.style_guide" type="textarea" :rows="2" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showEditDialog = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="handleEditProject">
          保存
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Plus } from '@element-plus/icons-vue'
import {
  getProject,
  updateProject,
  deleteProject,
  createVolume,
  updateVolume,
  deleteVolume,
  createChapter,
  deleteChapter,
} from '@/api/project'
import type { BaseApiResponse, Project, Volume, VolumeRequest, ChapterRequest } from '@/types/api'
import { ElMessage, ElMessageBox } from 'element-plus'
import type { FormInstance, FormRules } from 'element-plus'

const route = useRoute()
const router = useRouter()
const projectId = Number(route.params.id)

const loading = ref(false)
const saving = ref(false)
const project = ref<Project | null>(null)
const activeVolumes = ref<number | ''>('')

// Volume dialog
const showVolumeDialog = ref(false)
const editingVolume = ref<Volume | null>(null)
const volumeFormRef = ref<FormInstance>()
const volumeForm = reactive<VolumeRequest>({ title: '', description: '', sort_order: 0 })
const volumeRules: FormRules = {
  title: [{ required: true, message: '请输入卷标题', trigger: 'blur' }],
}

// Chapter dialog
const showChapterDialog = ref(false)
const chapterVolumeId = ref(0)
const chapterFormRef = ref<FormInstance>()
const chapterForm = reactive<ChapterRequest>({ title: '', summary: '', sort_order: 0 })
const chapterRules: FormRules = {
  title: [{ required: true, message: '请输入章节标题', trigger: 'blur' }],
}

// Edit project dialog
const showEditDialog = ref(false)
const editFormRef = ref<FormInstance>()
const editForm = reactive({
  name: '',
  description: '',
  genre: '',
  setting: '',
  style_guide: '',
})
const editRules: FormRules = {
  name: [{ required: true, message: '请输入项目名称', trigger: 'blur' }],
}

function statusTagType(status: string) {
  const map: Record<string, string> = { active: 'success', draft: 'info', completed: '', archived: 'warning' }
  return (map[status] || 'info') as '' | 'success' | 'warning' | 'info' | 'danger'
}

function statusLabel(status: string) {
  const map: Record<string, string> = { active: '进行中', draft: '草稿', completed: '已完成', archived: '已归档' }
  return map[status] || status
}

function chapterStatusType(status: string) {
  const map: Record<string, string> = { draft: 'info', writing: 'warning', completed: 'success' }
  return (map[status] || 'info') as '' | 'success' | 'warning' | 'info' | 'danger'
}

function chapterStatusLabel(status: string) {
  const map: Record<string, string> = { draft: '草稿', writing: '写作中', completed: '已完成' }
  return map[status] || status
}

async function fetchProject() {
  loading.value = true
  try {
    const res = await getProject(projectId)
    project.value = (res as unknown as BaseApiResponse<Project>).data || null
    if (project.value?.volumes?.length) {
      activeVolumes.value = project.value.volumes[0].id
    }
  } catch {
    // handled
  } finally {
    loading.value = false
  }
}

function editVolume(volume: Volume) {
  editingVolume.value = volume
  volumeForm.title = volume.title
  volumeForm.description = volume.description
  volumeForm.sort_order = volume.sort_order
  showVolumeDialog.value = true
}

async function handleSaveVolume() {
  if (!volumeFormRef.value) return
  await volumeFormRef.value.validate(async (valid) => {
    if (!valid) return
    saving.value = true
    try {
      if (editingVolume.value) {
        await updateVolume(projectId, editingVolume.value.id, volumeForm)
        ElMessage.success('卷已更新')
      } else {
        await createVolume(projectId, volumeForm)
        ElMessage.success('卷已创建')
      }
      showVolumeDialog.value = false
      editingVolume.value = null
      volumeForm.title = ''
      volumeForm.description = ''
      volumeForm.sort_order = 0
      await fetchProject()
    } catch {
      // handled
    } finally {
      saving.value = false
    }
  })
}

async function handleDeleteVolume(volumeId: number) {
  await ElMessageBox.confirm('确定要删除该卷及其所有章节吗？', '警告', { type: 'warning' })
  try {
    await deleteVolume(projectId, volumeId)
    ElMessage.success('卷已删除')
    await fetchProject()
  } catch {
    // handled
  }
}

function openAddChapter(volumeId: number) {
  chapterVolumeId.value = volumeId
  chapterForm.title = ''
  chapterForm.summary = ''
  chapterForm.sort_order = 0
  showChapterDialog.value = true
}

async function handleCreateChapter() {
  if (!chapterFormRef.value) return
  await chapterFormRef.value.validate(async (valid) => {
    if (!valid) return
    saving.value = true
    try {
      await createChapter(projectId, chapterVolumeId.value, chapterForm)
      ElMessage.success('章节已创建')
      showChapterDialog.value = false
      await fetchProject()
    } catch {
      // handled
    } finally {
      saving.value = false
    }
  })
}

async function handleDeleteChapter(volumeId: number, chapterId: number) {
  await ElMessageBox.confirm('确定要删除该章节吗？', '警告', { type: 'warning' })
  try {
    await deleteChapter(projectId, volumeId, chapterId)
    ElMessage.success('章节已删除')
    await fetchProject()
  } catch {
    // handled
  }
}

function goToEditor(volumeId: number, chapterId: number) {
  router.push(`/projects/${projectId}/volumes/${volumeId}/chapters/${chapterId}/edit`)
}

async function handleEditProject() {
  if (!editFormRef.value) return
  await editFormRef.value.validate(async (valid) => {
    if (!valid) return
    saving.value = true
    try {
      await updateProject(projectId, editForm)
      ElMessage.success('项目已更新')
      showEditDialog.value = false
      await fetchProject()
    } catch {
      // handled
    } finally {
      saving.value = false
    }
  })
}

async function handleDelete() {
  await ElMessageBox.confirm('确定要删除该项目吗？此操作不可撤销。', '危险操作', {
    type: 'warning',
    confirmButtonText: '确定删除',
    cancelButtonText: '取消',
  })
  try {
    await deleteProject(projectId)
    ElMessage.success('项目已删除')
    router.push('/dashboard')
  } catch {
    // handled
  }
}

onMounted(async () => {
  await fetchProject()
  if (project.value) {
    Object.assign(editForm, {
      name: project.value.name,
      description: project.value.description || '',
      genre: project.value.genre || '',
      setting: project.value.setting || '',
      style_guide: project.value.style_guide || '',
    })
  }
})
</script>

<style scoped>
.detail-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.page-title {
  font-size: 18px;
  font-weight: 600;
}

.info-card {
  margin-bottom: 20px;
}

.volumes-section {
  background: #fff;
  border-radius: 8px;
  padding: 20px;
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}

.section-header h3 {
  margin: 0;
  font-size: 16px;
}

.volume-title {
  display: flex;
  align-items: center;
  gap: 12px;
}

.volume-name {
  font-weight: 600;
  font-size: 15px;
}

.volume-desc {
  color: #909399;
  font-size: 13px;
}

.volume-actions {
  margin-bottom: 12px;
  display: flex;
  gap: 8px;
}

.chapter-table {
  margin-top: 8px;
}
</style>
