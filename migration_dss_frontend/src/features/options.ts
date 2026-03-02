import { useEffect, useMemo, useState } from 'react'
import {
  getEducationLevels,
  getExperienceLevels,
  getIndustries,
  getJobSkills,
  getJobTitles,
  getJobsIT,
  getVisa,
} from '@/api/endpoints'

const LS_SKILLS = 'migdss_skill_options_v2'
const LS_COUNTRIES = 'migdss_country_options_v1'
const LS_JOB_TITLES = 'migdss_job_title_options_v1'
const LS_INDUSTRIES = 'migdss_industry_options_v1'
const LS_EXPERIENCE_LEVELS = 'migdss_experience_levels_v1'
const LS_EDUCATION_LEVELS = 'migdss_education_levels_v1'

function normalizeSkill(s: string) {
  const x = String(s || '').trim()
  if (!x) return ''
  const low = x.toLowerCase()
  if (low === 'ai' || low === 'a.i.') return 'Artificial Intelligence'
  if (low === 'ml') return 'Machine Learning'
  // title-case words, preserve common tech casing where it matters
  if (low === 'javascript') return 'JavaScript'
  if (low === 'typescript') return 'TypeScript'
  if (low === 'node' || low === 'nodejs' || low === 'node.js') return 'Node.js'
  if (low === 'mongodb') return 'MongoDB'
  return x
    .split(/\s+/)
    .map((w) => w.charAt(0).toUpperCase() + w.slice(1))
    .join(' ')
}

function explodeSkills(raw: unknown): string[] {
  if (raw == null) return []
  if (Array.isArray(raw)) return raw.flatMap(explodeSkills)
  const s = String(raw)
  // some datasets store skills as a single string like "Python, React"
  return s
    .split(/[,;/|]+/)
    .map((x) => normalizeSkill(x))
    .filter(Boolean)
}

export function useSkillOptions() {
  const [skills, setSkills] = useState<string[]>([])
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    const cached = localStorage.getItem(LS_SKILLS)
    if (cached) {
      try {
        setSkills(JSON.parse(cached))
        return
      } catch {
        // fallthrough
      }
    }

    let alive = true
    ;(async () => {
      setLoading(true)
      try {
        const unique = new Set<string>()
        const rows = await getJobSkills()
        for (const s of rows) unique.add(String(s))

        const list = Array.from(unique)
          .map((s) => normalizeSkill(s))
          .filter(Boolean)
          .sort((a, b) => a.localeCompare(b))

        if (!alive) return
        setSkills(list)
        localStorage.setItem(LS_SKILLS, JSON.stringify(list))
      } finally {
        if (alive) setLoading(false)
      }
    })()

    return () => {
      alive = false
    }
  }, [])

  return { skills, loading }
}

function normalizeTitle(s: string) {
  return String(s || '').trim()
}

export function useJobTitleOptions() {
  const [jobTitles, setJobTitles] = useState<string[]>([])
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    const cached = localStorage.getItem(LS_JOB_TITLES)
    if (cached) {
      try {
        setJobTitles(JSON.parse(cached))
        return
      } catch {
        // fallthrough
      }
    }

    let alive = true
    ;(async () => {
      setLoading(true)
      try {
        const rows = await getJobTitles()
        const list = rows.map((t) => normalizeTitle(t)).filter(Boolean).sort((a, b) => a.localeCompare(b))
        if (!alive) return
        setJobTitles(list)
        localStorage.setItem(LS_JOB_TITLES, JSON.stringify(list))
      } finally {
        if (alive) setLoading(false)
      }
    })()

    return () => {
      alive = false
    }
  }, [])

  return { jobTitles, loading }
}


function normalizeIndustry(s: string) {
  return String(s || '').trim()
}

export function useIndustryOptions() {
  const [industries, setIndustries] = useState<string[]>([])
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    const cached = localStorage.getItem(LS_INDUSTRIES)
    if (cached) {
      try {
        setIndustries(JSON.parse(cached))
        return
      } catch {
        // fallthrough
      }
    }

    let alive = true
    ;(async () => {
      setLoading(true)
      try {
        const rows = await getIndustries()
        const list = rows.map((i) => normalizeIndustry(i)).filter(Boolean).sort((a, b) => a.localeCompare(b))
        if (!alive) return
        setIndustries(list)
        localStorage.setItem(LS_INDUSTRIES, JSON.stringify(list))
      } finally {
        if (alive) setLoading(false)
      }
    })()

    return () => {
      alive = false
    }
  }, [])

  return { industries, loading }
}


export function useExperienceLevelOptions() {
  const [experienceLevels, setExperienceLevels] = useState<string[]>([])
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    const cached = localStorage.getItem(LS_EXPERIENCE_LEVELS)
    if (cached) {
      try {
        setExperienceLevels(JSON.parse(cached))
        return
      } catch {
        // fallthrough
      }
    }

    let alive = true
    ;(async () => {
      setLoading(true)
      try {
        const rows = await getExperienceLevels()
        const list = rows.map((x) => String(x || '').trim()).filter(Boolean).sort((a, b) => a.localeCompare(b))
        if (!alive) return
        setExperienceLevels(list)
        localStorage.setItem(LS_EXPERIENCE_LEVELS, JSON.stringify(list))
      } finally {
        if (alive) setLoading(false)
      }
    })()

    return () => {
      alive = false
    }
  }, [])

  return { experienceLevels, loading }
}


export function useEducationLevelOptions() {
  const [educationLevels, setEducationLevels] = useState<string[]>([])
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    const cached = localStorage.getItem(LS_EDUCATION_LEVELS)
    if (cached) {
      try {
        setEducationLevels(JSON.parse(cached))
        return
      } catch {
        // fallthrough
      }
    }

    let alive = true
    ;(async () => {
      setLoading(true)
      try {
        const rows = await getEducationLevels()
        const unique = new Set(rows.map((x) => String(x || '').trim()).filter(Boolean))
        const list = Array.from(unique).sort((a, b) => a.localeCompare(b))

        if (!alive) return
        if (list.length) {
          setEducationLevels(list)
          localStorage.setItem(LS_EDUCATION_LEVELS, JSON.stringify(list))
        }
      } finally {
        if (alive) setLoading(false)
      }
    })()

    return () => {
      alive = false
    }
  }, [])

  return { educationLevels, loading }
}

export function useCountryOptions() {
  const [countries, setCountries] = useState<string[]>([])
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    const cached = localStorage.getItem(LS_COUNTRIES)
    if (cached) {
      try {
        setCountries(JSON.parse(cached))
        return
      } catch {
        // fallthrough
      }
    }

    let alive = true
    ;(async () => {
      setLoading(true)
      try {
        const unique = new Set<string>()

        // visa dataset is the best source for passport/destination lists
        const visa = await getVisa({ limit: 500, skip: 0 })
        for (const v of visa) {
          if (v?.passport) unique.add(String(v.passport))
          if (v?.destination) unique.add(String(v.destination))
          if (v?.country) unique.add(String(v.country))
        }

        // add job countries (first page)
        const jobs = await getJobsIT({ limit: 200, skip: 0 })
        for (const j of jobs) if (j?.country) unique.add(String(j.country))

        const list = Array.from(unique)
          .map((c) => c.trim())
          .filter(Boolean)
          .sort((a, b) => a.localeCompare(b))

        if (!alive) return
        setCountries(list)
        localStorage.setItem(LS_COUNTRIES, JSON.stringify(list))
      } finally {
        if (alive) setLoading(false)
      }
    })()

    return () => {
      alive = false
    }
  }, [])

  return { countries, loading }
}

export const LANGUAGE_OPTIONS: string[] = [
  'English',
  'Japanese',
  'Thai',
  'Korean',
  'Chinese',
  'Vietnamese',
  'Burmese',
  'Hindi',
  'Spanish',
  'French',
  'German',
  'Italian',
  'Portuguese',
  'Arabic',
  'Russian',
  'Dutch',
  'Swedish'
]
