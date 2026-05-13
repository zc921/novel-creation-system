<template>
  <div class="agents-page">
    <div class="page-header">
      <h2>智能体管理</h2>
      <el-button :icon="Refresh" @click="fetchAgents">刷新</el-button>
    </div>

    <el-row :gutter="20" v-loading="loading">
      <el-col
        v-for="agent in agents"
        :key="agent.agent_id"
        :xs="24"
        :sm="12"
        :md="8"
        :lg="6"
      >
        <el-card shadow="hover" class="agent-card">
          <div class="agent-header">
            <el-avatar :size="48" :icon="AvatarIcon" class="agent-avatar" />
            <div class="agent-title">
              <h3>{{ agent.agent_name }}</h3>
              <el-tag :type="agentStatusType(agent.status)" size="small">
                {{ agentStatusLabel(agent.status) }}
              </el-tag>
            </div>
          </div>

          <div class="agent-id">
            <span class="label">ID：</span>
            <el-text truncated>{{ agent.agent_id }}</el-text>
          </div>
        </el-card>
      </el-col>

      <el-col v-if="!loading && agents.length === 0" :span="24">
        <el-empty description="暂无可用的智能体" />
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { Refresh, Avatar as AvatarIcon } from '@element-plus/icons-vue'
import { getAgents } from '@/api/project'

interface AgentInfo {
  agent_id: string
  agent_name: string
  status: string
}

const loading = ref(false)
const agents = ref<AgentInfo[]>([])

function agentStatusType(status: string) {
  const map: Record<string, string> = {
    available: 'success',
    online: 'success',
    offline: 'info',
    busy: 'warning',
    error: 'danger',
  }
  return (map[status] || 'info') as '' | 'success' | 'warning' | 'info' | 'danger'
}

function agentStatusLabel(status: string) {
  const map: Record<string, string> = {
    available: '可用',
    online: '在线',
    offline: '离线',
    busy: '忙碌',
    error: '异常',
  }
  return map[status] || status
}

async function fetchAgents() {
  loading.value = true
  try {
    const res = await getAgents()
    agents.value = (res as any).data || []
  } catch {
    // handled
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  fetchAgents()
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

.agent-card {
  margin-bottom: 20px;
  border-radius: 8px;
  transition: transform 0.2s;
}
.agent-card:hover { transform: translateY(-2px); }

.agent-header {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 12px;
}
.agent-avatar {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  flex-shrink: 0;
}
.agent-title {
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.agent-title h3 { margin: 0; font-size: 16px; color: #303133; }

.agent-id {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 12px;
}
.label { font-size: 13px; color: #909399; }
</style>
