import { useMemo, useState } from 'react'
import {
  Alert,
  Box,
  Button,
  Card,
  CardContent,
  Divider,
  Grid,
  MenuItem,
  Stack,
  TextField,
  Typography,
} from '@mui/material'
import { Controller, useForm } from 'react-hook-form'
import type { ProfileCreate } from '@/api/types'
import { createProfile } from '@/api/endpoints'
import { useAppState } from '@/features/appState'
import {
  useCountryOptions,
  useEducationLevelOptions,
  useExperienceLevelOptions,
  useIndustryOptions,
  useJobTitleOptions,
  useSkillOptions,
  LANGUAGE_OPTIONS,
} from '@/features/options'
import Autocomplete from '@mui/material/Autocomplete'
import { useNavigate } from 'react-router-dom'

export default function ProfilePage() {
  const nav = useNavigate()
  const { setProfile, setRun } = useAppState()
  const { skills, loading: skillsLoading } = useSkillOptions()
  const { jobTitles, loading: jobTitlesLoading } = useJobTitleOptions()
  const { industries, loading: industriesLoading } = useIndustryOptions()
  const { experienceLevels, loading: experienceLevelsLoading } = useExperienceLevelOptions()
  const { educationLevels, loading: educationLevelsLoading } = useEducationLevelOptions()
  const { countries, loading: countriesLoading } = useCountryOptions()

  const [error, setError] = useState<string | null>(null)
  const [saving, setSaving] = useState(false)
  const isInDataset = (value: string | null | undefined, options: string[]) => {
    const raw = String(value || '').trim().toLowerCase()
    if (!raw) return false
    return options.some((opt) => opt.trim().toLowerCase() === raw)
  }

  const defaults: ProfileCreate = useMemo(
    () => ({
      age: 23,
      gender: null,
      current_location: '',
      target_country: '',
      job_title: '',
      industry: '',
      experience_level: '',
      language_proficiency: '',
      education_level: '',
      skills: [],
      languages: ['English'],
      experience_years: 0,
    }),
    []
  )

  const { control, handleSubmit, formState } = useForm<ProfileCreate>({
    defaultValues: defaults,
    mode: 'onChange',
  })

  const onSubmit = async (values: ProfileCreate) => {
    setError(null)
    setSaving(true)
    try {
      const payload: ProfileCreate = {
        ...values,
        skills: (values.skills || []).map((s) => s.trim()).filter(Boolean),
        languages: (values.languages || []).map((l) => l.trim()).filter(Boolean),
      }
      const created = await createProfile(payload)
      setProfile(created)
      setRun(null) // new profile -> clear old run
      nav('/results')
    } catch (e: any) {
      setError(e?.response?.data?.detail || e?.message || 'Failed to create profile')
    } finally {
      setSaving(false)
    }
  }

  return (
    <Box>
      <Stack spacing={1} sx={{ mb: 2 }}>
        <Typography variant="h4" sx={{ fontWeight: 900 }}>
          Profile
        </Typography>
        <Typography sx={{ opacity: 0.75 }}>
          Fill in your details.
        </Typography>
      </Stack>

      {error && (
        <Alert severity="error" sx={{ mb: 2 }}>
          {error}
        </Alert>
      )}

      <Card elevation={0} sx={{ border: '1px solid rgba(0,0,0,0.08)', borderRadius: 4 }}>
        <CardContent>
          <Stack spacing={2} component="form" onSubmit={handleSubmit(onSubmit)}>
            <Grid container spacing={2}>
              <Grid item xs={12} md={3}>
                <Controller
                  name="age"
                  control={control}
                  rules={{ required: true, min: 10, max: 100 }}
                  render={({ field }) => (
                    <TextField
                      {...field}
                      type="number"
                      label="Age"
                      fullWidth
                      inputProps={{ min: 10, max: 100 }}
                    />
                  )}
                />
              </Grid>

              <Grid item xs={12} md={3}>
                <Controller
                  name="gender"
                  control={control}
                  render={({ field }) => (
                    <TextField {...field} select label="Gender (optional)" fullWidth value={field.value || ''}>
                      <MenuItem value="">Prefer not to say</MenuItem>
                      <MenuItem value="Male">Male</MenuItem>
                      <MenuItem value="Female">Female</MenuItem>
                      <MenuItem value="Other">Other</MenuItem>
                    </TextField>
                  )}
                />
              </Grid>

              <Grid item xs={12} md={6}>
                <Controller
                  name="current_location"
                  control={control}
                  rules={{ required: true, minLength: 2 }}
                  render={({ field }) => (
                    <TextField
                      {...field}
                      select
                      label="Passport / Current country"
                      fullWidth
                      helperText={countriesLoading ? 'Loading countries…' : ''}
                    >
                      <MenuItem value="">Select…</MenuItem>
                      {countries.map((c) => (
                        <MenuItem key={c} value={c}>
                          {c}
                        </MenuItem>
                      ))}
                    </TextField>
                  )}
                />
              </Grid>

              <Grid item xs={12} md={6}>
                <Controller
                  name="target_country"
                  control={control}
                  rules={{
                    required: 'Target country is required',
                    validate: (value) => {
                      if (countriesLoading || countries.length === 0) return true
                      return isInDataset(value, countries) || 'Not found'
                    },
                  }}
                  render={({ field, fieldState }) => (
                    <Autocomplete
                      freeSolo
                      options={countries}
                      loading={countriesLoading}
                      value={field.value || ''}
                      onChange={(_, value) => field.onChange(value || '')}
                      onInputChange={(_, value, reason) => {
                        if (reason === 'input') field.onChange(value)
                      }}
                      renderInput={(params) => (
                        <TextField
                          {...params}
                          label="Target country"
                          placeholder='Start typing (e.g., "Canada", "Germany")'
                          error={!!fieldState.error}
                          helperText={
                            fieldState.error?.message ||
                            (countriesLoading ? 'Loading countries ...' : '')
                          }
                          fullWidth
                        />
                      )}
                    />
                  )}
                />
              </Grid>

              <Grid item xs={12} md={4}>
                <Controller
                  name="job_title"
                  control={control}
                  rules={{
                    required: 'Job title is required',
                    validate: (value) => {
                      if (jobTitlesLoading || jobTitles.length === 0) return true
                      return isInDataset(value, jobTitles) || 'Not found'
                    },
                  }}
                  render={({ field, fieldState }) => (
                    <Autocomplete
                      freeSolo
                      options={jobTitles}
                      loading={jobTitlesLoading}
                      value={field.value || ''}
                      onChange={(_, value) => field.onChange(value || '')}
                      onInputChange={(_, value, reason) => {
                        if (reason === 'input') field.onChange(value)
                      }}
                      renderInput={(params) => (
                        <TextField
                          {...params}
                          label="Job title"
                          placeholder='Start typing (e.g., "AI Architect", "Data Scientist")'
                          error={!!fieldState.error}
                          helperText={
                            fieldState.error?.message ||
                            (jobTitlesLoading ? 'Loading job titles ...' : '')
                          }
                          fullWidth
                        />
                      )}
                    />
                  )}
                />
              </Grid>

              <Grid item xs={12} md={4}>
                <Controller
                  name="industry"
                  control={control}
                  rules={{
                    required: 'Industry is required',
                    validate: (value) => {
                      if (industriesLoading || industries.length === 0) return true
                      return isInDataset(value, industries) || 'Not found '
                    },
                  }}
                  render={({ field, fieldState }) => (
                    <Autocomplete
                      freeSolo
                      options={industries}
                      loading={industriesLoading}
                      value={field.value || ''}
                      onChange={(_, value) => field.onChange(value || '')}
                      onInputChange={(_, value, reason) => {
                        if (reason === 'input') field.onChange(value)
                      }}
                      renderInput={(params) => (
                        <TextField
                          {...params}
                          label="Industry"
                          placeholder='Start typing (e.g., "Information Technology", "Finance")'
                          error={!!fieldState.error}
                          helperText={
                            fieldState.error?.message ||
                            (industriesLoading ? 'Loading industries ...' : '')
                          }
                          fullWidth
                        />
                      )}
                    />
                  )}
                />
              </Grid>

              <Grid item xs={12} md={4}>
                <Controller
                  name="experience_level"
                  control={control}
                  rules={{
                    required: 'Experience level is required',
                    validate: (value) => {
                      if (experienceLevelsLoading || experienceLevels.length === 0) return true
                      return isInDataset(value, experienceLevels) || 'Not found'
                    },
                  }}
                  render={({ field, fieldState }) => (
                    <Autocomplete
                      freeSolo
                      options={experienceLevels}
                      loading={experienceLevelsLoading}
                      value={field.value || ''}
                      onChange={(_, value) => field.onChange(value || '')}
                      onInputChange={(_, value, reason) => {
                        if (reason === 'input') field.onChange(value)
                      }}
                      renderInput={(params) => (
                        <TextField
                          {...params}
                          label="Experience level"
                          placeholder='Start typing (e.g., "Entry-level", "Mid-level", "Senior")'
                          error={!!fieldState.error}
                          helperText={
                            fieldState.error?.message ||
                            (experienceLevelsLoading ? 'Loading experience levels...' : '')
                          }
                          fullWidth
                        />
                      )}
                    />
                  )}
                />
              </Grid>

              <Grid item xs={12} md={4}>
                <Controller
                  name="education_level"
                  control={control}
                  rules={{ required: true }}
                  render={({ field }) => (
                    <Autocomplete
                      freeSolo
                      options={educationLevels}
                      loading={educationLevelsLoading}
                      value={field.value || ''}
                      onChange={(_, value) => field.onChange(value || '')}
                      onInputChange={(_, value, reason) => {
                        if (reason === 'input') field.onChange(value)
                      }}
                      renderInput={(params) => (
                        <TextField
                          {...params}
                          label="Education level"
                          placeholder="Start typing (e.g., Bachelor's degree, Master's degree)"
                          fullWidth
                        />
                      )}
                    />
                  )}
                />
              </Grid>

              <Grid item xs={12} md={4}>
                <Controller
                  name="experience_years"
                  control={control}
                  render={({ field }) => (
                    <TextField {...field} type="number" label="Experience (years)" fullWidth inputProps={{ min: 0, max: 60 }} />
                  )}
                />
              </Grid>

            

              <Grid item xs={12} md={6}>
                <Controller
                  name="skills"
                  control={control}
                  render={({ field }) => (
                    <Autocomplete
                      multiple
                      options={skills}
                      loading={skillsLoading}
                      value={field.value || []}
                      onChange={(_, value) => field.onChange(value)}
                      filterSelectedOptions
                      renderInput={(params) => (
                        <TextField
                          {...params}
                          label="Skills"
                          placeholder='Choose from dataset skills (e.g., "Python", "React", "AWS")'
                        />
                      )}
                    />
                  )}
                />
              </Grid>

              <Grid item xs={12} md={6}>
                <Controller
                  name="languages"
                  control={control}
                  render={({ field }) => (
                    <Autocomplete
                      multiple
                      freeSolo
                      options={LANGUAGE_OPTIONS}
                      value={field.value || []}
                      onChange={(_, value) => field.onChange(value)}
                      filterSelectedOptions
                      renderInput={(params) => (
                        <TextField
                          {...params}
                          label="Languages"
                          placeholder="Type (e.g.English, Japanese)…"
                        />
                      )}
                    />
                  )}
                />
              </Grid>
            </Grid>

            <Divider />

            <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1.5} justifyContent="flex-end">
              <Button variant="outlined" onClick={() => nav('/results')}>Go to Results</Button>
              <Button
                type="submit"
                variant="contained"
                disabled={!formState.isValid || saving}
                sx={{ borderRadius: 3, px: 3 }}
              >
                {saving ? 'Saving…' : 'Create Profile'}
              </Button>
            </Stack>
          </Stack>
        </CardContent>
      </Card>
    </Box>
  )
}
