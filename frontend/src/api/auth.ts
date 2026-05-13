import client from './client'

// ── Types aligned with backend src/models/schemas.py ──

export interface LoginPayload {
  username: string
  password: string
}

export interface RegisterPayload {
  username: string
  email: string
  password: string
}

export interface UpdateProfilePayload {
  email?: string
  password?: string
}

export interface AuthData {
  access_token: string
  token_type: string
  user_id: string
}

export interface UserProfile {
  id: string
  username: string
  email: string
  role: string
  is_active: boolean
  created_at: string
}

export interface BaseApiResponse<T = unknown> {
  code: number
  message: string
  data?: T
  request_id?: string
  timestamp?: string
}

// ── Auth API functions ──

/**
 * Login with username and password.
 * Returns access_token and user_id on success.
 */
export async function login(username: string, password: string): Promise<BaseApiResponse<AuthData>> {
  const response = await client.post('/auth/login', {
    username,
    password,
  } satisfies LoginPayload)
  return response as unknown as BaseApiResponse<AuthData>
}

/**
 * Register a new user account.
 * Returns access_token and user_id on success.
 */
export async function register(
  username: string,
  email: string,
  password: string,
): Promise<BaseApiResponse<AuthData>> {
  const response = await client.post('/auth/register', {
    username,
    email,
    password,
  } satisfies RegisterPayload)
  return response as unknown as BaseApiResponse<AuthData>
}

/**
 * Get the current authenticated user's profile.
 */
export async function getProfile(): Promise<BaseApiResponse<UserProfile>> {
  const response = await client.get('/auth/me')
  return response as unknown as BaseApiResponse<UserProfile>
}

/**
 * Update the current user's profile (email and/or password).
 */
export async function updateProfile(data: UpdateProfilePayload): Promise<BaseApiResponse> {
  const response = await client.put('/auth/me', data)
  return response as unknown as BaseApiResponse
}
