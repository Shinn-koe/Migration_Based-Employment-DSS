import { useEffect, useMemo, useState } from 'react'
import {
  Alert,
  Box,
  Button,
  Card,
  CardContent,
  Divider,
  Grid,
  Stack,
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableRow,
  Typography,
} from '@mui/material'
import type { RunInsights } from '@/api/types'
import { useAppState } from '@/features/appState'
import { createRun, getVisa } from '@/api/endpoints'
import { ChartCard } from '@/components/ChartCard'
import { Bar } from 'react-chartjs-2'
import { baseChartOptions } from '@/components/charts'
import { countryNameToFlag } from '@/utils/flags'
import { useNavigate } from 'react-router-dom'

// --- Insights helpers (used only in InsightsSection) ---
const getConfidenceExplanation = (label?: string) => {
  if (label === 'High') return 'The top recommendation is clearly ahead of the alternatives, so the result is more stable.'
  if (label === 'Medium') return 'The top recommendation is ahead, but nearby options are competitive—small changes in priorities could change the order.'
  return 'Several countries score similarly, so the ranking is sensitive—your preferences (visa vs salary vs cost) can change the outcome.'
}
const getConfidenceWhy = (confidence?: RunInsights['confidence']) => {
  const gap = confidence?.score_gap_top1_vs_2
  const score = confidence?.score
  const bullets: string[] = []
  if (typeof gap === 'number') {
    if (gap >= 6) bullets.push('The #1 option is far ahead of #2.')
    else if (gap >= 2) bullets.push('The #1 option is ahead, but not by a huge margin.')
    else bullets.push('The top options are very close in score.')
  }
  if (typeof score === 'number') {
    if (score >= 0.75) bullets.push('Signals were consistent across factors (salary, cost, visa).')
    else if (score >= 0.55) bullets.push('Some signals were strong, but there are tradeoffs.')
    else bullets.push('Signals were mixed or limited, so results may vary.')
  }
  bullets.push('Try the scenario presets below to see how priorities change the top results.')
  return bullets
}
const visaRequirementToScore = (requirement?: string | number | null) => {
  if (typeof requirement === 'number' && Number.isFinite(requirement)) {
    if (requirement <= -1) return 1.0
    if (requirement === 0) return 0.6
    if (requirement > 0) return 0.2
  }
  const s = String(requirement || '').trim().toLowerCase()
  if (!s) return 0.3
  if (s.includes('visa-free') || s.includes('visa free')) return 1.0
  if (s.includes('on arrival') || s.includes('visa on arrival') || s.includes('visa-on-arrival')) return 0.7
  if (s.includes('e-visa') || s.includes('e visa') || s.includes('evisa') || s.includes('eta')) return 0.6
  if (s.includes('required')) return 0.2
  return 0.3
}
const polishBullet = (s: string) => {
  if (!s) return s
  s = s.replace(/\(impact\s*~?[\d.]+\s*points?\)/gi, '').trim()
  s = s.replace(/\(≈?[\d.]+\s*points?\)/gi, '').trim()
  s = s.replace(/high salary potential/gi, 'Strong salary potential')
  s = s.replace(/better visa accessibility/gi, 'Easier visa path')
  s = s.replace(/good affordability/gi, 'Good affordability')
  s = s.replace(/\s{2,}/g, ' ').trim()
  return s
}

function renderInlineSummary(text: string) {
  const parts = text.split(/(\*\*[^*]+\*\*)/g)
  return parts.map((p, i) =>
    p.startsWith('**') && p.endsWith('**') ? (
      <strong key={i}>{p.slice(2, -2)}</strong>
    ) : (
      <span key={i}>{p}</span>
    )
  )
}

/** Insights: single Summary at top, confidence with explanation, What this means, then cards (no duplicate summary). */
function InsightsSection({ insights }: { insights: RunInsights }) {
  const summary = insights.summary ?? ''
  const confidence = insights.confidence
  const cards = (insights.cards ?? []).filter(
    (c) => c.type !== 'summary' && !(c.title ?? '').toLowerCase().includes('overall summary')
  )
  const preferredVsTop1 = insights.comparisons?.preferred_vs_top1
  const preferred = preferredVsTop1?.preferred ?? insights.preferred_country
  const top1 = preferredVsTop1?.top1
  const mainReasonsLower = preferredVsTop1?.main_reasons_preferred_lower ?? []
  const top1WhySuggested = (top1 && insights.countries?.[top1]?.why_suggested) ? insights.countries[top1].why_suggested!.slice(0, 2).map(polishBullet) : []

  const whatThisMeansBullets: string[] = []
  if (preferred && top1) {
    const preferredIsTop1 = preferred.toLowerCase() === top1.toLowerCase()
    const preferredInTop5 = Object.keys(insights.countries ?? {}).some((c) => c.toLowerCase() === preferred.toLowerCase())
    if (preferredIsTop1) {
      whatThisMeansBullets.push('Great alignment: your preferred choice is also the top recommendation.')
    } else if (preferredInTop5) {
      whatThisMeansBullets.push('Good news: your preferred country is already in the top results.')
    } else if (mainReasonsLower.length > 0) {
      whatThisMeansBullets.push(
        `Your preferred country is competitive but ranked lower mainly due to: ${mainReasonsLower.slice(0, 2).map(polishBullet).join(' ')}`
      )
    }
    if (top1WhySuggested.length > 0) {
      whatThisMeansBullets.push(`The top pick wins mainly because: ${top1WhySuggested.join(' ')}`)
    } else {
      whatThisMeansBullets.push(`The top pick (${top1}) wins mainly because of stronger signals on salary, affordability, or visa—see the cards below.`)
    }
  }
  whatThisMeansBullets.push('If visa matters most, follow the visa preset; if salary matters most, follow the salary preset.')

  const cardTitle = (title?: string) => {
    if (!title) return title
    if (title.includes('Your profile context used in scoring')) return 'Profile used'
    if (title.includes('What-if presets')) return 'Try different priorities'
    return title
  }

  return (
    <Stack spacing={2.5}>
      {/* Single Summary at top */}
      {summary && (
        <Box>
          <Typography sx={{ fontWeight: 800, mb: 0.5 }}>Summary</Typography>
          <Typography component="div" sx={{ opacity: 0.9 }}>
            {renderInlineSummary(summary)}
          </Typography>
        </Box>
      )}

      {/* Confidence: badge + explanation + Why this confidence? */}
      {confidence?.label && (
        <Box>
          <Typography sx={{ fontWeight: 800, mb: 0.5 }}>
            Confidence: <Box component="span" sx={{ px: 1, py: 0.25, borderRadius: 1, bgcolor: 'action.selected' }}>{confidence.label}</Box>
          </Typography>
          <Typography variant="body2" sx={{ opacity: 0.9, mb: 1 }}>
            {getConfidenceExplanation(confidence.label)}
          </Typography>
          <Typography variant="body2" sx={{ fontWeight: 700, mb: 0.5 }}>Why this confidence?</Typography>
          <Box component="ul" sx={{ m: 0, pl: 2 }}>
            {getConfidenceWhy(confidence).map((b, i) => (
              <Typography key={i} component="li" variant="body2" sx={{ opacity: 0.9 }}>
                {b}
              </Typography>
            ))}
          </Box>
        </Box>
      )}

      {/* What this means for you */}
      {whatThisMeansBullets.length > 0 && (
        <Box>
          <Typography sx={{ fontWeight: 800, mb: 0.5 }}>What this means</Typography>
          <Box component="ul" sx={{ m: 0, pl: 2 }}>
            {whatThisMeansBullets.map((b, i) => (
              <Typography key={i} component="li" variant="body2" sx={{ opacity: 0.9 }}>
                {b}
              </Typography>
            ))}
          </Box>
        </Box>
      )}

      {/* Cards (summary-type skipped) */}
      {cards.length > 0 && (
        <Stack spacing={1.5}>
          {cards.map((card, idx) => (
            <Box key={idx}>
              <Typography sx={{ fontWeight: 800, mb: 0.5 }}>{cardTitle(card.title)}</Typography>
              {card.content && (
                <Typography variant="body2" sx={{ whiteSpace: 'pre-line', opacity: 0.9 }}>
                  {renderInlineSummary(card.content)}
                </Typography>
              )}
              {card.bullets && card.bullets.length > 0 && (
                <Box component="ul" sx={{ m: 0, pl: 2 }}>
                  {card.bullets.map((b, i) => (
                    <Typography key={i} component="li" variant="body2" sx={{ opacity: 0.9 }}>
                      {polishBullet(b)}
                    </Typography>
                  ))}
                </Box>
              )}
            </Box>
          ))}
        </Stack>
      )}

      {/* Score breakdown by country */}
      {insights.countries && Object.keys(insights.countries).length > 0 && (
        <Box>
          <Typography sx={{ fontWeight: 800, mb: 1 }}>Score breakdown by country</Typography>
          <Stack spacing={1}>
            {Object.entries(insights.countries).map(([country, data]) => {
              const breakdown = data?.score_breakdown?.model
              const comps = breakdown?.components_0_to_100 ?? {}
              return (
                <Box key={country} sx={{ pl: 1, borderLeft: '3px solid rgba(249,115,22,0.4)' }}>
                  <Typography sx={{ fontWeight: 700 }}>{country}</Typography>
                  <Typography variant="body2" sx={{ opacity: 0.85 }}>
                    Model final score: {typeof breakdown?.final_score === 'number' ? breakdown.final_score.toFixed(4) : '—'}
                  </Typography>
                  <Typography variant="body2" sx={{ opacity: 0.75 }}>
                    Components (0–100): salary {comps.salary ?? '—'}, affordability {comps.cost ?? '—'}, visa {comps.visa ?? '—'}
                  </Typography>
                  {data?.why_suggested && data.why_suggested.length > 0 && (
                    <Box component="ul" sx={{ m: 0, pl: 2, mt: 0.5 }}>
                      {data.why_suggested.slice(0, 3).map((w, i) => (
                        <Typography key={i} component="li" variant="body2" sx={{ opacity: 0.85 }}>
                          {polishBullet(w)}
                        </Typography>
                      ))}
                    </Box>
                  )}
                </Box>
              )
            })}
          </Stack>
        </Box>
      )}
    </Stack>
  )
}

export default function ResultsPage() {
  const { profile, run, setRun } = useAppState()
  const nav = useNavigate()

  // Accent palette: warm orange tones.
  const BLUE = '#f97316'

  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [targetVisaDatasetScore, setTargetVisaDatasetScore] = useState<number | null>(null)

  const result = run?.result || null

  const fmtUsd = (n?: number | null) =>
    typeof n === 'number' && Number.isFinite(n) ? `$${Math.round(n).toLocaleString()}` : 'N/A'
  const fmtScore = (n?: number | null, digits = 4) =>
    typeof n === 'number' && Number.isFinite(n) ? n.toFixed(digits) : 'N/A'
  const fmtMyanmarDate = (iso?: string | null) => {
    if (!iso) return 'N/A'
    const d = new Date(iso)
    if (!Number.isFinite(d.getTime())) return 'N/A'
    return new Intl.DateTimeFormat('en-GB', {
      dateStyle: 'medium',
      timeZone: 'Asia/Yangon',
    }).format(d)
  }

  const livingExpenseFromIndex = (costIndex?: number | null) => {
    if (typeof costIndex !== 'number' || !Number.isFinite(costIndex)) return null
    // Keep consistent with backend ml_engine recommendation rule.
    return costIndex * 50 * 12
  }

  const annualLivingExpenseFromCostIndex = (costIndex?: number | null) => {
    if (typeof costIndex !== 'number' || !Number.isFinite(costIndex)) return null
    // Rough conversion from cost index to annual USD (transparent estimate).
    return 24000 * (costIndex / 100)
  }

  const modelRanked = useMemo(() => {
    if (!result) return []
    if (result.top_recommendations?.length) return [...result.top_recommendations]
    return [...(result.viable || [])].sort(
      (a, b) =>
        Number((b.indices as any)?.model_final_score ?? (b.indices as any)?.score ?? 0) -
        Number((a.indices as any)?.model_final_score ?? (a.indices as any)?.score ?? 0)
    )
  }, [result])

  const topViable = useMemo(() => {
    return modelRanked.slice(0, 5)
  }, [modelRanked])

  const topRecommendations = useMemo(() => {
    return modelRanked.slice(0, 5)
  }, [modelRanked])

  useEffect(() => {
    let alive = true
    const passport = String(profile?.current_location || '').trim()
    const destination = String(profile?.target_country || '').trim()
    if (!passport || !destination) {
      setTargetVisaDatasetScore(null)
      return () => {
        alive = false
      }
    }

    ;(async () => {
      try {
        const rows = await getVisa({ passport, destination, limit: 5 })
        const req = rows?.[0]?.requirement as string | number | null | undefined
        const score = visaRequirementToScore(req ?? null)
        if (alive) setTargetVisaDatasetScore(score)
      } catch {
        if (alive) setTargetVisaDatasetScore(null)
      }
    })()

    return () => {
      alive = false
    }
  }, [profile?.current_location, profile?.target_country])

  const targetSummary = useMemo(() => {
    if (!result) return null
    if (result.target_country_summary) {
      const s = result.target_country_summary
      return {
        country: s.country || profile?.target_country || 'N/A',
        salary: typeof s.expected_salary_usd === 'number' ? s.expected_salary_usd : null,
        annualExpense: typeof s.living_expense_usd_year === 'number' ? s.living_expense_usd_year : null,
        remaining: typeof s.remaining_balance_usd_year === 'number' ? s.remaining_balance_usd_year : null,
      }
    }

    const targetRaw = (profile?.target_country || '').trim()
    const target = targetRaw.toLowerCase()
    const pool = result.viable || []
    let row: any = null
    if (target) row = pool.find((x: any) => String(x?.country || '').trim().toLowerCase() === target)

    const lc: any = row?.living_cost || {}
    const costIndex = lc.cost_index ?? lc.costIndex ?? lc.cost_of_living_index
    const annualExpense = annualLivingExpenseFromCostIndex(typeof costIndex === 'number' ? costIndex : null)
    const salary = typeof row?.expected_salary_usd === 'number' ? row.expected_salary_usd : null
    const remaining = salary != null && annualExpense != null ? salary - annualExpense : null

    return {
      country: targetRaw || 'N/A',
      salary,
      annualExpense,
      remaining,
    }
  }, [profile, result])

  const targetVisaScore = useMemo(() => {
    const targetRaw = (profile?.target_country || '').trim().toLowerCase()
    if (!targetRaw) return 0.3
    const pool = result?.viable || []
    const row = pool.find((x: any) => String(x?.country || '').trim().toLowerCase() === targetRaw)
    const visaScore = (row?.indices as any)?.visa_score
    if (typeof visaScore === 'number' && Number.isFinite(visaScore)) return visaScore

    const summaryScore = result?.target_country_summary?.visa_score
    if (typeof summaryScore === 'number' && Number.isFinite(summaryScore)) return summaryScore

    const summaryReq = result?.target_country_summary?.visa_requirement
    if (summaryReq != null && String(summaryReq).trim() !== '') return visaRequirementToScore(summaryReq)

    if (typeof targetVisaDatasetScore === 'number' && Number.isFinite(targetVisaDatasetScore)) {
      return targetVisaDatasetScore
    }

    return 0.3
  }, [profile, result, targetVisaDatasetScore])


  const jobsBar = useMemo(() => {
    return {
      labels: topViable.map((v) => v.country),
      datasets: [
        {
          label: 'Sample job count',
          data: topViable.map((v) => v.sample_job_count),
          backgroundColor: BLUE,
          borderColor: BLUE,
          borderWidth: 2,
          borderRadius: 10,
        },
      ],
    }
  }, [topViable, BLUE])

  const runNow = async () => {
    if (!profile?.id) {
      setError('Create a profile first.')
      nav('/profile')
      return
    }
    setLoading(true)
    setError(null)
    try {
      const r = await createRun({ profile_id: profile.id, overrides: {} })
      setRun(r)
    } catch (e: any) {
      setError(e?.message || 'Run failed')
    } finally {
      setLoading(false)
    }
  }

  return (
    <Box>
      <Stack spacing={1} sx={{ mb: 2 }}>
        <Typography variant="h4" sx={{ fontWeight: 900 }}>
          Results
        </Typography>
        <Typography sx={{ opacity: 0.75 }}>
          Run the recommendation engine and view large, clear charts.
        </Typography>
      </Stack>

      {!profile && (
        <Alert severity="warning" sx={{ mb: 2 }}>
          No profile yet. Go to <b>Profile</b> to create one.
        </Alert>
      )}

      {error && (
        <Alert severity="error" sx={{ mb: 2 }}>
          {error}
        </Alert>
      )}

      <Card elevation={0} sx={{ border: '1px solid rgba(0,0,0,0.08)', borderRadius: 4, mb: 2 }}>
        <CardContent>
          <Stack direction={{ xs: 'column', sm: 'row' }} alignItems={{ sm: 'center' }} spacing={1.5}>
            <Box sx={{ flex: 1 }}>
              <Typography sx={{ fontWeight: 900 }}>Run analysis</Typography>
              
            </Box>
            <Button
              variant="contained"
              onClick={runNow}
              disabled={loading || !profile}
              sx={{ borderRadius: 3, px: 3 }}
            >
              {loading ? 'Running…' : 'Run'}
            </Button>
          </Stack>

          {run && (
            <Stack direction={{ xs: 'column', md: 'row' }} spacing={2} sx={{ mt: 2 }}>
              <Box>
                <Typography variant="body2" sx={{ opacity: 0.7 }}>
                  Status
                </Typography>
                <Typography sx={{ fontWeight: 900 }}>{run.status}</Typography>
              </Box>
              <Box>
                <Typography variant="body2" sx={{ opacity: 0.7 }}>
                  Engine
                </Typography>
                <Typography sx={{ fontWeight: 900 }}>{run.engine_version}</Typography>
              </Box>
              <Box>
                <Typography variant="body2" sx={{ opacity: 0.7 }}>
                  Created
                </Typography>
                <Typography sx={{ fontWeight: 900 }}>{fmtMyanmarDate(run.created_at)}</Typography>
              </Box>
            </Stack>
          )}
        </CardContent>
      </Card>

      {!result ? (
        <Alert severity="info">Run to generate recommendations.</Alert>
      ) : (
        <Grid container spacing={2}>
          <Grid item xs={12}>
            <Card elevation={0} sx={{ border: '1px solid rgba(0,0,0,0.08)', borderRadius: 4 }}>
              <CardContent>
                <Typography sx={{ fontWeight: 900, mb: 1 }}>Output Summary</Typography>
                <Divider sx={{ mb: 1.5 }} />
                <Grid container spacing={1.5}>
                  <Grid item xs={12} md={3}>
                    <Typography variant="body2" sx={{ opacity: 0.7 }}>Current country</Typography>
                    <Typography sx={{ fontWeight: 800 }}>{profile?.current_location || 'N/A'}</Typography>
                  </Grid>
                  <Grid item xs={12} md={3}>
                    <Typography variant="body2" sx={{ opacity: 0.7 }}>Job title</Typography>
                    <Typography sx={{ fontWeight: 800 }}>{profile?.job_title || 'N/A'}</Typography>
                  </Grid>
                  <Grid item xs={12} md={3}>
                    <Typography variant="body2" sx={{ opacity: 0.7 }}>Experience</Typography>
                    <Typography sx={{ fontWeight: 800 }}>
                      {profile?.experience_years != null ? `${profile.experience_years} years` : 'N/A'}
                    </Typography>
                  </Grid>
                  <Grid item xs={12} md={3}>
                    <Typography variant="body2" sx={{ opacity: 0.7 }}>Target country</Typography>
                    <Typography sx={{ fontWeight: 800 }}>{targetSummary?.country || profile?.target_country || 'N/A'}</Typography>
                  </Grid>

                  <Grid item xs={12} md={3}>
                    <Typography variant="body2" sx={{ opacity: 0.7 }}>Living expense (USD/year)</Typography>
                    <Typography sx={{ fontWeight: 800 }}>{fmtUsd(targetSummary?.annualExpense)}</Typography>
                  </Grid>
                  <Grid item xs={12} md={3}>
                    <Typography variant="body2" sx={{ opacity: 0.7 }}>Expected salary (USD/year)</Typography>
                    <Typography sx={{ fontWeight: 800 }}>{fmtUsd(targetSummary?.salary)}</Typography>
                  </Grid>
                  <Grid item xs={12} md={3}>
                    <Typography variant="body2" sx={{ opacity: 0.7 }}>Remaining after living costs (USD/year)</Typography>
                    <Typography sx={{ fontWeight: 800 }}>{fmtUsd(targetSummary?.remaining)}</Typography>
                  </Grid>
                  <Grid item xs={12} md={3}>
                    <Typography variant="body2" sx={{ opacity: 0.7 }}>Visa score (target country)</Typography>
                    <Typography sx={{ fontWeight: 800 }}>{fmtScore(targetVisaScore, 4)}</Typography>
                  </Grid>
                </Grid>
              </CardContent>
            </Card>
          </Grid>

          <Grid item xs={12}>
            <ChartCard
              title="Top viable countries"
              subtitle="Sample job counts (top 5)"
              height={420}
            >
              <Box sx={{ width: '100%', height: '100%' }}>
                <Bar options={baseChartOptions as any} data={jobsBar as any} />
              </Box>
            </ChartCard>
          </Grid>

          <Grid item xs={12}>
            <Stack direction="row" justifyContent="space-between" alignItems="baseline" sx={{ mt: 1 }}>
              <Typography variant="h6" sx={{ fontWeight: 900 }}>
                Recommended countries
              </Typography>
              <Typography variant="body2" sx={{ opacity: 0.7 }}>
                Cards include country + flag
              </Typography>
            </Stack>
          </Grid>

          <Grid item xs={12}>
            <Card elevation={0} sx={{ border: '1px solid rgba(0,0,0,0.08)', borderRadius: 4 }}>
              <CardContent>
                <Typography sx={{ fontWeight: 900, mb: 1 }}>Top 5 recommendations with reasoning</Typography>
                <Divider sx={{ mb: 1.5 }} />
                <Table size="small">
                  <TableHead>
                    <TableRow>
                      <TableCell sx={{ fontWeight: 800 }}>Country</TableCell>
                      <TableCell sx={{ fontWeight: 800 }}>Final score</TableCell>
                      <TableCell sx={{ fontWeight: 800 }}>Visa score</TableCell>
                      <TableCell sx={{ fontWeight: 800 }}>Expected salary (USD/year)</TableCell>
                      <TableCell sx={{ fontWeight: 800 }}>Living expense (USD/year)</TableCell>
                      <TableCell sx={{ fontWeight: 800 }}>Remaining after living costs (USD/year)</TableCell>
                    </TableRow>
                  </TableHead>
                  <TableBody>
                    {topRecommendations.map((r) => (
                      <TableRow key={`top-${r.country}`}>
                        <TableCell>{`${countryNameToFlag(r.country)} ${r.country}`}</TableCell>
                        <TableCell>
                          {fmtScore(
                            typeof (r.indices as any)?.model_final_score === 'number'
                              ? (r.indices as any).model_final_score
                              : typeof (r.indices as any)?.score === 'number'
                                ? (r.indices as any).score
                                : null,
                            6
                          )}
                        </TableCell>
                        <TableCell>
                          {fmtScore(
                            typeof (r.indices as any)?.visa_score === 'number'
                              ? (r.indices as any).visa_score
                              : null,
                            4
                          )}
                        </TableCell>
                        <TableCell>{fmtUsd(typeof r.expected_salary_usd === 'number' ? r.expected_salary_usd : null)}</TableCell>
                        <TableCell>
                          {(() => {
                            const lc: any = r.living_cost || {}
                            const costIndex = lc.cost_index ?? lc.costIndex ?? lc.cost_of_living_index
                            return fmtUsd(livingExpenseFromIndex(typeof costIndex === 'number' ? costIndex : null))
                          })()}
                        </TableCell>
                        <TableCell>
                          {(() => {
                            const lc: any = r.living_cost || {}
                            const costIndex = lc.cost_index ?? lc.costIndex ?? lc.cost_of_living_index
                            const livingExpense = livingExpenseFromIndex(typeof costIndex === 'number' ? costIndex : null)
                            const salary = typeof r.expected_salary_usd === 'number' ? r.expected_salary_usd : null
                            const remaining = salary != null && livingExpense != null ? salary - livingExpense : null
                            return fmtUsd(remaining)
                          })()}
                        </TableCell>
                        
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </CardContent>
            </Card>
          </Grid>

          {result.insights && (result.insights as RunInsights).summary != null && (
            <Grid item xs={12}>
              <Card elevation={0} sx={{ border: '1px solid rgba(0,0,0,0.08)', borderRadius: 4 }}>
                <CardContent>
                  <Typography sx={{ fontWeight: 900, mb: 1 }}>
                    How the final score is explained
                  </Typography>
                  <Divider sx={{ mb: 1.5 }} />
                  <InsightsSection insights={result.insights as RunInsights} />
                </CardContent>
              </Card>
            </Grid>
          )}

        </Grid>
      )}
    </Box>
  )
}
