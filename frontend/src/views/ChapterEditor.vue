<template>
  <div v-loading="loading" class="chapter-editor">
    <!-- Toolbar -->
    <div class="editor-toolbar">
      <el-page-header
        @back="router.push(`/projects/${projectId}`)"
      >
        <template #content>
          <span class="page-title">{{ chapter?.title || '章节编辑' }}</span>
        </template>
      </el-page-header>
      <div class="toolbar-actions">
        <el-tag v-if="chapter" :type="statusType(chapter.status)" size="small">
          {{ statusLabel(chapter.status) }}
        </el-tag>
        <span v-if="chapter" class="word-count">
          字数：{{ wordCount }}
        </span>
        <el-button type="primary" :loading="saving" @click="handleSave">
          保存
        </el-button>
      </div>
    </div>

    <!-- Editor body -->
    <el-row v-if="chapter" :gutter="16" class="editor-body">
      <!-- Main editor -->
      <el-col :span="16">
        <el-card shadow="never" class="editor-card">
          <div class="editor-header">
            <el-input
              v-model="editTitle"
              placeholder="章节标题"
              class="title-input"
              size="large"
            />
          </div>
          <el-input
            v-model="editContent"
            type="textarea"
            :autosize="{ minRows: 24, maxRows: 60 }"
            placeholder="在此输入章节内容..."
            class="content-textarea"
          />
        </el-card>
      </el-col>

      <!-- Side panel -->
      <el-col :span="8">
        <!-- Chapter info -->
        <el-card shadow="never" class="side-card">
          <template #header>
            <span>章节信息</span>
          </template>
          <el-form label-width="70px" size="small">
            <el-form-item label="概要">
              <el-input
                v-model="editSummary"
                type="textarea"
                :rows="4"
                placeholder="章节概要"
              />
            </el-form-item>
            <el-form-item label="状态">
              <el-select v-model="editStatus" style="width: 100%">
                <el-option label="草稿" value="draft" />
                <el-option label="写作中" value="writing" />
                <el-option label="已完成" value="completed" />
              </el-select>
            </el-form-item>
            <el-form-item label="排序">
              <el-input-number v-model="editSortOrder" :min="0" />
            </el-form-item>
          </el-form>
        </el-card>

        <!-- Scripts list -->
        <el-card shadow="never" class="side-card" style="margin-top: 16px">
          <template #header>
            <div class="scripts-header">
              <span>AI 片段</span>
              <el-button size="small" type="primary" plain @click="handleGenerate">
                生成
              </el-button>
            </div>
          </template>
          <div v-if="chapter.scripts?.length" class="scripts-list">
            <div
              v-for="script in chapter.scripts"
              :key="script.id"
              class="script-item"
            >
              <div class="script-meta">
                <el-tag size="small" :type="script.script_type === 'ai' ? 'success' : 'info'">
                  {{ script.script_type === 'ai' ? 'AI生成' : '手动' }}
                </el-tag>
                <span class="script-date">{{ formatDate(script.created_at) }}</span>
              </div>
              <p class="script-preview">{{ script.content?.slice(0, 100) }}...</p>
              <el-button link type="primary" size="small" @click="insertScript(script.content)">
                插入到正文
              </el-button>
            </div>
          </div>
          <el-empty v-else description="暂无AI片段" :image-size="60" />
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { getChapter, updateChapter } from '@/api/project'
import type { BaseApiResponse, Chapter } from '@/types/api'
import { ElMessage } from 'element-plus'

const route = useRoute()
const router = useRouter()

const projectId = Number(route.params.projectId)
const volumeId = Number(route.params.volumeId)
const chapterId = Number(route.params.chapterId)

const loading = ref(false)
const saving = ref(false)
const chapter = ref<Chapter | null>(null)

// Editable fields
const editTitle = ref('')
const editContent = ref('')
const editSummary = ref('')
const editStatus = ref('draft')
const editSortOrder = ref(0)

const wordCount = computed(() => {
  return editContent.value.replace(/\s/g, '').length
})

function statusType(status: string) {
  const map: Record<string, string> = { draft: 'info', writing: 'warning', completed: 'success' }
  return (map[status] || 'info') as '' | 'success' | 'warning' | 'info' | 'danger'
}

function statusLabel(status: string) {
  const map: Record<string, string> = { draft: '草稿', writing: '写作中', completed: '已完成' }
  return map[status] || status
}

function formatDate(dateStr: string) {
  if (!dateStr) return ''
  return new Date(dateStr).toLocaleString('zh-CN')
}

function insertScript(content: string) {
  if (editContent.value) {
    editContent.value += '\n\n' + content
  } else {
    editContent.value = content
  }
}

function handleGenerate() {
  ElMessage.info('AI生成功能开发中...')
}

async function fetchChapter() {
  loading.value = true
  try {
    const res = await getChapter(projectId, volumeId, chapterId)
    chapter.value = (res as unknown as BaseApiResponse<Chapter>).data || null
    if (chapter.value) {
      editTitle.value = chapter.value.title
      editContent.value = chapter.value.content || ''
      editSummary.value = chapter.value.summary || ''
      editStatus.value = chapter.value.status || 'draft'
      editSortOrder.value = chapter.value.sort_order || 0
    }
  } catch {
    // handled
  } finally {
    loading.value = false
  }
}

async function handleSave() {
  saving.value = true
  try {
    await updateChapter(projectId, volumeId, chapterId, {
      title: editTitle.value,
      content: editContent.value,
      summary: editSummary.value,
      status: editStatus.value,
      sort_order: editSortOrder.value,
    })
    ElMessage.success('保存成功')
    await fetchChapter()
  } catch {
    // handled
  } finally {
    saving.value = false
  }
}

onMounted(() => {
  fetchChapter()
})
</script>

<style scoped>
.editor-toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
  background: #fff;
  padding: 12px 20px;
  border-radius: 8px;
}

.page-title {
  font-size: 16px;
  font-weight: 600;
}

.toolbar-actions {
  display: flex;
  align-items: center;
  gap: 12px;
}

.word-count {
  color: #909399;
  font-size: 13px;
}

.editor-body {
  min-height: calc(100vh - 200px);
}

.editor-card {
  height: 100%;
}

.editor-header {
  margin-bottom: 12px;
}

.title-input :deep(.el-input__inner) {
  font-size: 20px;
  font-weight: 600;
  border: none;
  padding: 0;
}

.content-textarea :deep(.el-textarea__inner) {
  font-size: 15px;
  line-height: 1.8;
  border: none;
  padding: 0;
  box-shadow: none;
  resize: none;
}

.side-card {
  margin-bottom: 0;
}

.scripts-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.scripts-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.script-item {
  padding: 10px;
  background: #f5f7fa;
  border-radius: 6px;
}

.script-meta {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 6px;
}

.script-date {
  font-size: 12px;
  color: #909399;
}

.script-preview {
  margin: 0 0 6px;
  font-size: 13px;
  color: #606266;
  line-height: 1.5;
}
</style>
