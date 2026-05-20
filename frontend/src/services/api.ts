export const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000'

export type AuthUser = {
  user_id: number
  full_name: string
  email: string
  role: string
  is_active: boolean
}

export type LoginResponse = {
  message: string
  user_id: number
  role: string
  access_token: string
  token_type: string
}

export type RegisterResponse = {
  message: string
  user_id: number
}

export type DepartmentItem = { id: number; name: string; college: string }
export type IndustryItem = { id: number; name: string }
export type SkillItem = { id: number; name: string }
export type ToolItem = { id: number; name: string }
export type CityItem = { id: number; name: string; state: string }

export type StudentProfileDetails = {
  student_id: number
  user_id: number
  full_name: string
  email: string
  matric_no: string
  level: string
  department: DepartmentItem
  skills: SkillItem[]
  tools: ToolItem[]
  preferred_industries: IndustryItem[]
  preferred_cities: CityItem[]
  free_text_skills: string[]
}

export type RecommendationItem = {
  company_id: number
  company_name: string
  industry_name: string
  city_name: string | null
  city_state: string | null
  company_type: string
  verified: boolean
  similarity_score: number
  ml_score: number
  industry_score: number
  location_score: number
  final_score: number
  rank_position: number
  highlights: string[]
  // Phase C additions: named evidence + stipend info, so the recommendation
  // card can show real reasons rather than just numbers.
  overlapping_skills: string[]
  overlapping_tools: string[]
  pays_stipend: boolean
  stipend_amount_naira: number | null
  description: string | null
  website_url: string | null
}

export type RecommendationResponse = {
  session_id: number
  strategy: string
  strict_location: boolean
  ml_model_used: boolean
  total_candidates: number
  recommended_count: number
  score_threshold: number
  // Phase C tiered shape, the recommender returns all matches above a
  // threshold and groups them into prominence tiers for the UI.
  top_companies: RecommendationItem[]      // ranks 1..5
  strong_matches: RecommendationItem[]     // ranks 6..10
  other_matches: RecommendationItem[]      // ranks 11..end
  recommendations: RecommendationItem[]    // the flat full list
}

// ---------- Admin / ML metrics types ----------

export type MLModelMetrics = {
  accuracy: number
  precision: number
  recall: number
  f1: number
  roc_auc?: number | null
  cv_f1_mean?: number | null
  cv_f1_std?: number | null
  feature_importance: Record<string, number>
}

export type MLMetricsResponse = {
  chosen_model: 'random_forest' | 'logistic_regression'
  trained_at: string
  samples_total: number
  samples_dropped_unresolved_company: number
  class_distribution: Record<string, number>
  random_forest: MLModelMetrics
  logistic_regression: MLModelMetrics
}

export type MLRetrainResponse = {
  message: string
  metrics: MLMetricsResponse
}

// ---------- Admin CSV import types ----------

export type CSVImportRowError = {
  row_index: number
  reason: string
  raw?: Record<string, string | null>
}

export type CSVImportResponse = {
  message: string
  inserted: number
  skipped: number
  warnings: CSVImportRowError[]
  errors: CSVImportRowError[]
  total_rows_seen: number
  success_label_inserted: number
}

// ---------- Strategy comparison ----------

export type StrategyComparisonItem = {
  strategy: 'hybrid_v1' | 'content_only' | 'ml_only'
  label: string
  weight_summary: string
  ml_model_used: boolean
  top_5: RecommendationItem[]
}

export type StrategyComparisonResponse = {
  total_candidates: number
  score_threshold: number
  strategies: StrategyComparisonItem[]
  hybrid_unique_company_ids: number[]
  hybrid_unique_company_names: string[]
}

// ---------- Dashboard summary ----------

export type ProfileCompleteness = {
  has_profile: boolean
  department_name: string | null
  level: string | null
  skill_count: number
  tool_count: number
  preferred_industry_count: number
  preferred_city_count: number
  free_text_skill_count: number
  completeness_percent: number
  missing: string[]
}

export type LatestRecommendationCompany = {
  company_id: number
  company_name: string
  industry_name: string
  city_name: string | null
  final_score: number
  rank_position: number
}

export type LatestRecommendationSnapshot = {
  session_id: number
  recommendation_strategy: string
  top_companies: LatestRecommendationCompany[]
}

export type QuickStats = {
  marketplace_company_count: number
  bookmark_count: number
  history_session_count: number
}

export type AdminStats = {
  historical_placement_count: number
  model_chosen_name: string | null
  model_trained_at: string | null
  model_f1: number | null
}

export type DashboardSummaryResponse = {
  user_full_name: string
  role: string
  profile: ProfileCompleteness
  latest_recommendation: LatestRecommendationSnapshot | null
  quick_stats: QuickStats
  admin_stats: AdminStats | null
}

export type MarketplaceCompany = {
  id: number
  name: string
  industry_id: number
  industry_name: string
  city_id: number | null
  city_name: string | null
  city_state: string | null
  company_type: string
  description: string | null
  website_url: string | null
  internship_roles: string | null
  verified: boolean
  is_active: boolean
  pays_stipend: boolean
  stipend_amount_naira: number | null
}

export type MarketplaceResponse = {
  total: number
  items: MarketplaceCompany[]
}

export type BookmarkItem = {
  id: number
  name: string
  industry_name: string
  city_name: string | null
  city_state: string | null
  company_type: string
  verified: boolean
  is_active: boolean
}

export type BookmarkResponse = {
  message: string
  company_id: number
  already_bookmarked: boolean
}

export type BookmarkListResponse = {
  total: number
  items: BookmarkItem[]
}

// History. List of past recommendation sessions plus full session details.

export type RecommendationHistorySession = {
  session_id: number
  recommendation_strategy: string
  result_count: number
  created_at: string
}

export type RecommendationHistoryResponse = {
  sessions: RecommendationHistorySession[]
}

export type RecommendationHistoryResult = {
  company_id: number
  company_name: string
  industry_name: string
  city_name: string | null
  rank_position: number
  final_score: number
}

export type RecommendationSessionDetails = {
  session_id: number
  recommendation_strategy: string
  created_at: string
  results: RecommendationHistoryResult[]
}

// Admin companies. Same shape as MarketplaceCompany but with edit fields.

export type CompanyAdminItem = {
  id: number
  name: string
  industry_id: number
  industry_name: string
  city_id: number | null
  city_name: string | null
  city_state: string | null
  company_type: string
  description: string | null
  website_url: string | null
  internship_roles: string | null
  verified: boolean
  is_active: boolean
  pays_stipend: boolean
  stipend_amount_naira: number | null
}

export type CompanyListResponse = {
  total: number
  items: CompanyAdminItem[]
}

// Admin taxonomy. Master lists for industries, skills, tools.

export type TaxonomyEntry = {
  id: number
  name: string
}

export type TaxonomyListResponse = {
  resource: string
  total: number
  items: TaxonomyEntry[]
}

// Auth token storage. Keeps the JWT in localStorage between refreshes.

const TOKEN_KEY = 'siwes_recommender_token'

export const getToken = (): string | null => {
  try {
    return localStorage.getItem(TOKEN_KEY)
  } catch {
    return null
  }
}

export const setToken = (token: string): void => {
  try {
    localStorage.setItem(TOKEN_KEY, token)
  } catch {
    // ignore quota or disabled storage
  }
}

export const clearToken = (): void => {
  try {
    localStorage.removeItem(TOKEN_KEY)
  } catch {
    // ignore
  }
}

// Error formatting. Pydantic returns `detail` as an array of error objects
// on validation failures; turn that into one readable sentence.

const friendlyField = (loc: unknown[]): string => {
  const parts = loc
    .filter((p, i) => !(i === 0 && (p === 'body' || p === 'query' || p === 'path')))
    .map((p) => (typeof p === 'string' ? p.replace(/_/g, ' ') : `#${p}`))
  return parts.join(' > ')
}

const formatErrorDetail = (payload: unknown, status: number): string => {
  const fallback = `Request failed (${status})`
  if (payload == null) return fallback
  if (typeof payload === 'string') return payload || fallback

  if (typeof payload === 'object' && 'detail' in payload) {
    const detail = (payload as { detail: unknown }).detail
    if (typeof detail === 'string' && detail.trim()) return detail
    if (Array.isArray(detail)) {
      const messages = detail
        .map((item) => {
          if (typeof item === 'string') return item
          if (item && typeof item === 'object') {
            const obj = item as { msg?: unknown; loc?: unknown[] }
            const msg = typeof obj.msg === 'string' ? obj.msg : ''
            const field = Array.isArray(obj.loc) ? friendlyField(obj.loc) : ''
            if (msg && field) return `${field}: ${msg}`
            if (msg) return msg
            if (field) return field
          }
          return ''
        })
        .filter(Boolean)
      if (messages.length === 0) return fallback
      if (messages.length === 1) return messages[0]
      return `Please fix: ${messages.join('; ')}`
    }
    if (detail && typeof detail === 'object') {
      try { return JSON.stringify(detail) } catch { return fallback }
    }
  }
  return fallback
}

// HTTP helper. Thin wrapper around fetch that prepends API_BASE_URL,
// sets JSON content-type, attaches the bearer token when auth is true,
// and turns non-2xx responses into Error(detail) for the caller.

export const apiFetch = async <T = unknown>(
  path: string,
  init: RequestInit = {},
  auth: boolean = true,
): Promise<T> => {
  const headers = new Headers(init.headers)
  if (!headers.has('Content-Type') && init.body && typeof init.body === 'string') {
    headers.set('Content-Type', 'application/json')
  }
  if (auth) {
    const token = getToken()
    if (token) headers.set('Authorization', `Bearer ${token}`)
  }

  const res = await fetch(`${API_BASE_URL}${path}`, { ...init, headers })

  if (res.status === 204) {
    return undefined as T
  }

  let payload: unknown = null
  const text = await res.text()
  if (text) {
    try {
      payload = JSON.parse(text)
    } catch {
      payload = text
    }
  }

  if (!res.ok) {
    const detail = formatErrorDetail(payload, res.status)
    throw new Error(detail)
  }

  return payload as T
}
