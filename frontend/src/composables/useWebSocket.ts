import { ref, onUnmounted, type Ref } from 'vue'

export interface WebSocketMessage {
  type: string
  [key: string]: unknown
}

export interface UseWebSocketOptions {
  /** 自动重连 */
  autoReconnect?: boolean
  /** 重连间隔（毫秒） */
  reconnectInterval?: number
  /** 最大重连次数 */
  maxReconnectAttempts?: number
  /** 心跳间隔（毫秒），0 表示不发心跳 */
  heartbeatInterval?: number
  /** 连接成功回调 */
  onOpen?: (event: Event) => void
  /** 消息回调 */
  onMessage?: (data: WebSocketMessage) => void
  /** 关闭回调 */
  onClose?: (event: CloseEvent) => void
  /** 错误回调 */
  onError?: (event: Event) => void
}

export interface UseWebSocketReturn {
  /** WebSocket 实例 */
  ws: Ref<WebSocket | null>
  /** 连接状态 */
  isConnected: Ref<boolean>
  /** 是否正在重连 */
  isReconnecting: Ref<boolean>
  /** 重连次数 */
  reconnectCount: Ref<number>
  /** 最近收到的消息 */
  lastMessage: Ref<WebSocketMessage | null>
  /** 建立连接 */
  connect: () => void
  /** 断开连接 */
  disconnect: () => void
  /** 发送 JSON 消息 */
  send: (data: WebSocketMessage) => void
  /** 发送文本消息 */
  sendText: (text: string) => void
}

const DEFAULT_RECONNECT_INTERVAL = 3000
const DEFAULT_MAX_RECONNECT = 10
const DEFAULT_HEARTBEAT = 30000

export function useWebSocket(
  url: Ref<string> | string,
  options: UseWebSocketOptions = {}
): UseWebSocketReturn {
  const {
    autoReconnect = true,
    reconnectInterval = DEFAULT_RECONNECT_INTERVAL,
    maxReconnectAttempts = DEFAULT_MAX_RECONNECT,
    heartbeatInterval = DEFAULT_HEARTBEAT,
    onOpen,
    onMessage,
    onClose,
    onError,
  } = options

  const ws = ref<WebSocket | null>(null)
  const isConnected = ref(false)
  const isReconnecting = ref(false)
  const reconnectCount = ref(0)
  const lastMessage = ref<WebSocketMessage | null>(null)

  let heartbeatTimer: ReturnType<typeof setInterval> | null = null
  let reconnectTimer: ReturnType<typeof setTimeout> | null = null
  let manualClose = false

  function getUrl(): string {
    return typeof url === 'string' ? url : url.value
  }

  function startHeartbeat() {
    stopHeartbeat()
    if (heartbeatInterval > 0) {
      heartbeatTimer = setInterval(() => {
        send({ type: 'ping' })
      }, heartbeatInterval)
    }
  }

  function stopHeartbeat() {
    if (heartbeatTimer) {
      clearInterval(heartbeatTimer)
      heartbeatTimer = null
    }
  }

  function scheduleReconnect() {
    if (!autoReconnect || manualClose) return
    if (reconnectCount.value >= maxReconnectAttempts) {
      isReconnecting.value = false
      return
    }
    isReconnecting.value = true
    reconnectTimer = setTimeout(() => {
      reconnectCount.value++
      connect()
    }, reconnectInterval)
  }

  function connect() {
    if (ws.value && ws.value.readyState <= WebSocket.OPEN) {
      ws.value.close()
    }

    manualClose = false

    try {
      const socket = new WebSocket(getUrl())

      socket.onopen = (event) => {
        isConnected.value = true
        isReconnecting.value = false
        reconnectCount.value = 0
        startHeartbeat()
        onOpen?.(event)
      }

      socket.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data) as WebSocketMessage
          lastMessage.value = data
          onMessage?.(data)
        } catch {
          // 非 JSON 消息，直接包装
          const msg: WebSocketMessage = { type: 'raw', content: event.data }
          lastMessage.value = msg
          onMessage?.(msg)
        }
      }

      socket.onclose = (event) => {
        isConnected.value = false
        stopHeartbeat()
        ws.value = null
        onClose?.(event)
        if (!manualClose) {
          scheduleReconnect()
        }
      }

      socket.onerror = (event) => {
        onError?.(event)
      }

      ws.value = socket
    } catch {
      scheduleReconnect()
    }
  }

  function disconnect() {
    manualClose = true
    stopHeartbeat()
    if (reconnectTimer) {
      clearTimeout(reconnectTimer)
      reconnectTimer = null
    }
    isReconnecting.value = false
    reconnectCount.value = 0
    if (ws.value) {
      ws.value.close()
      ws.value = null
    }
  }

  function send(data: WebSocketMessage) {
    if (ws.value && ws.value.readyState === WebSocket.OPEN) {
      ws.value.send(JSON.stringify(data))
    }
  }

  function sendText(text: string) {
    if (ws.value && ws.value.readyState === WebSocket.OPEN) {
      ws.value.send(text)
    }
  }

  onUnmounted(() => {
    disconnect()
  })

  return {
    ws,
    isConnected,
    isReconnecting,
    reconnectCount,
    lastMessage,
    connect,
    disconnect,
    send,
    sendText,
  }
}
