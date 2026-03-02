import React, { useMemo } from 'react'
import { AppBar, Box, Button, Container, CssBaseline, Stack, Toolbar, Typography } from '@mui/material'
import PersonRoundedIcon from '@mui/icons-material/PersonRounded'
import InsightsRoundedIcon from '@mui/icons-material/InsightsRounded'
import DeleteSweepRoundedIcon from '@mui/icons-material/DeleteSweepRounded'
import { useLocation, useNavigate } from 'react-router-dom'
import { useAppState } from '@/features/appState'

type NavItem = { label: string; path: string; icon: React.ReactNode }

export function AppShell({ children }: { children: React.ReactNode }) {
  const navigate = useNavigate()
  const location = useLocation()
  const { clearAll } = useAppState()

  const nav: NavItem[] = useMemo(
    () => [
      { label: 'Profile', path: '/profile', icon: <PersonRoundedIcon /> },
      { label: 'Results', path: '/results', icon: <InsightsRoundedIcon /> },
    ],
    []
  )

  return (
    <Box
      sx={{
        minHeight: '100vh',
        background:
          'radial-gradient(circle at 0% 0%, rgba(249,115,22,0.15), transparent 34%), radial-gradient(circle at 100% 0%, rgba(251,146,60,0.14), transparent 34%), linear-gradient(180deg, #fff9f3 0%, #fff7ed 62%, #fff1e6 100%)',
      }}
    >
      <CssBaseline />
      <AppBar
        position="sticky"
        elevation={0}
        sx={{
          backgroundColor: 'rgba(250, 252, 255, 0.78)',
          borderBottom: '1px solid rgba(249, 115, 22, 0.2)',
          color: '#0f172a',
          backdropFilter: 'blur(10px)',
        }}
      >
        <Container maxWidth="xl">
          <Toolbar disableGutters sx={{ py: 1, gap: 2 }}>
            <Stack direction="row" spacing={1.2} alignItems="center" sx={{ mr: 2 }}>
              <Box
                sx={{
                  width: 28,
                  height: 28,
                  borderRadius: '9px',
                  background: 'linear-gradient(135deg, #f97316 0%, #fb923c 100%)',
                  boxShadow: '0 8px 18px rgba(249,115,22,0.35)',
                }}
              />
              <Typography variant="h6" sx={{ fontWeight: 800, letterSpacing: 0.2 }}>
                Migration DSS
              </Typography>
            </Stack>

            <Stack direction="row" spacing={1} sx={{ flexWrap: 'wrap' }}>
              {nav.map((item) => {
                const active = location.pathname === item.path
                return (
                  <Button
                    key={item.path}
                    onClick={() => navigate(item.path)}
                    startIcon={item.icon}
                    variant={active ? 'contained' : 'text'}
                    sx={{
                      borderRadius: 999,
                      px: 2,
                      fontWeight: 700,
                      textTransform: 'none',
                      bgcolor: active ? '#f97316' : 'transparent',
                      color: active ? '#ffffff' : '#1e293b',
                      '&:hover': {
                        bgcolor: active ? '#ea580c' : 'rgba(249, 115, 22, 0.1)',
                      },
                    }}
                  >
                    {item.label}
                  </Button>
                )
              })}
            </Stack>

            <Box sx={{ flex: 1 }} />
            <Button
              aria-label="clear"
              startIcon={<DeleteSweepRoundedIcon />}
              onClick={() => {
                clearAll()
                navigate('/profile')
              }}
              variant="outlined"
              sx={{ borderRadius: 999, textTransform: 'none', fontWeight: 700 }}
            >
              Reset
            </Button>
          </Toolbar>
        </Container>
      </AppBar>

      <Container
        maxWidth="xl"
        component="main"
        sx={{
          py: { xs: 2, md: 3 },
        }}
      >
        <Box
          sx={{
            borderRadius: 5,
            backgroundColor: 'rgba(255, 255, 255, 0.9)',
            border: '1px solid rgba(249, 115, 22, 0.14)',
            boxShadow: '0 12px 28px rgba(249, 115, 22, 0.1)',
            p: { xs: 2, md: 3 },
          }}
        >
          {children}
        </Box>
      </Container>
    </Box>
  )
}
