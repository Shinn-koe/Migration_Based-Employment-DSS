export type EducationLevel = string

export interface ProfileCreate {
  age: number
  gender?: string | null
  current_location: string
  target_country: string
  job_title: string
  industry: string
  experience_level: string
  language_proficiency?: string
  education_level: EducationLevel
  skills?: string[]
  languages?: string[]
  experience_years?: number
}

export interface ProfileOut extends ProfileCreate {
  id: string
  created_at: string
}

export interface RunCreate {
  profile_id: string
  overrides?: Record<string, unknown>
}

export interface LivingCostRow {
  country?: string
  cost_index?: number
  rent_index?: number
  groceries_index?: number
  restaurant_price_index?: number
  local_purchasing_power_index?: number
  [k: string]: unknown
}

export interface EngineResult {
  profile_summary?: {
    age?: number
    education_level?: string
    skills_count?: number
    [k: string]: unknown
  }
  viable: Array<{
    country: string
    sample_job_count: number
    expected_salary_usd?: number
    salary_range_usd?: { min?: number; max?: number }
    living_cost: LivingCostRow | null
    visa_requirement?: string | number | null
    requirements?: {
      education?: string | null
      top_skills?: string[]
      experience_level?: string | null
    }
    indices?: Record<string, unknown>
    notes?: string[]
    reasoning?: string
  }>
  rejected: Array<{
    country: string
    reason_codes: string[]
    requirement?: string
  }>
  engine_meta?: Record<string, unknown>
  target_country_summary?: {
    country?: string | null
    expected_salary_usd?: number | null
    living_expense_usd_year?: number | null
    remaining_balance_usd_year?: number | null
    cost_of_living_index?: number | null
    visa_requirement?: string | number | null
    visa_score?: number | null
    source_pool_size?: number
    notes?: string[]
  }
  top_recommendations?: Array<{
    country: string
    sample_job_count: number
    expected_salary_usd?: number
    salary_range_usd?: { min?: number; max?: number }
    living_cost: LivingCostRow | null
    visa_requirement?: string | number | null
    requirements?: {
      education?: string | null
      top_skills?: string[]
      experience_level?: string | null
    }
    indices?: Record<string, unknown>
    notes?: string[]
    reasoning?: string
  }>
  insights?: RunInsights | null
}

export interface RunInsights {
  summary?: string
  preferred_country?: string
  confidence?: { score?: number; label?: string; score_gap_top1_vs_2?: number }
  cards?: Array<{ type?: string; title?: string; content?: string; bullets?: string[] }>
  countries?: Record<string, {
    rank?: number
    score?: number
    tags?: string[]
    score_breakdown?: {
      model?: { final_score?: number; components_0_to_100?: Record<string, number> }
      engine_adjustments_0_to_100?: Record<string, number>
    }
    why_suggested?: string[]
    why_lower_than_top1?: string[]
  }>
  preferred?: Record<string, unknown>
  comparisons?: {
    preferred_vs_top1?: {
      preferred?: string
      top1?: string
      score_gap?: number
      main_reasons_preferred_lower?: string[]
    }
    [k: string]: unknown
  }
  presets?: Record<string, string[]>
}

export interface RunOut {
  id: string
  created_at: string
  profile_id: string
  engine_version: string
  status: string
  error_message?: string | null
  input_snapshot: Record<string, unknown>
  result?: EngineResult | null
}

export interface JobIT {
  job_id: string
  title: string
  country: string
  salary_usd: number
  skills: string[]
  experience_level: string
  employment_type: string
  education_required: string
  years_experience: number
  industry: string
  posting_date: number
  salary_currency: string
  company_size: string
}

export interface DatasetSummary {
  jobs_it: { count: number }
  living_cost: { count: number }
  visa_required: { count: number }
}
