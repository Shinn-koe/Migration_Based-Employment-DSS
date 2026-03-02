import { api } from './client'
import type { DatasetSummary, JobIT, ProfileCreate, ProfileOut, RunCreate, RunOut } from './types'

export async function health(): Promise<{ status: string; [k: string]: unknown }> {
  const { data } = await api.get('/health')
  return data
}

export async function createProfile(payload: ProfileCreate): Promise<ProfileOut> {
  const { data } = await api.post('/profiles', payload)
  return data
}

export async function getProfile(profileId: string): Promise<ProfileOut> {
  const { data } = await api.get(`/profiles/${profileId}`)
  return data
}

export async function createRun(payload: RunCreate): Promise<RunOut> {
  const { data } = await api.post('/runs', payload)
  return data
}

export async function datasetSummary(): Promise<DatasetSummary> {
  const { data } = await api.get('/datasets/summary')
  return data
}

export async function getJobsIT(params?: {
  country?: string
  q?: string
  limit?: number
  skip?: number
}): Promise<JobIT[]> {
  const { data } = await api.get('/jobs/it', { params })
  return data
}

export async function getJobTitles(): Promise<string[]> {
  const { data } = await api.get('/jobs/it/titles')
  return data
}

export async function getIndustries(): Promise<string[]> {
  const { data } = await api.get('/jobs/it/industries')
  return data
}

export async function getExperienceLevels(): Promise<string[]> {
  const { data } = await api.get('/jobs/it/experience-levels')
  return data
}

export async function getJobSkills(): Promise<string[]> {
  const { data } = await api.get('/jobs/it/skills')
  return data
}

export async function getEducationLevels(): Promise<string[]> {
  const { data } = await api.get('/jobs/it/education-levels')
  return data
}

export async function getLivingCost(params?: { country?: string; limit?: number; skip?: number }): Promise<any[]> {
  const { data } = await api.get('/living-cost', { params })
  return data
}

export async function getVisa(params?: { passport?: string; destination?: string; limit?: number; skip?: number }): Promise<any[]> {
  const { data } = await api.get('/visa', { params })
  return data
}
