import { Card, CardContent, CardHeader, Divider, Typography } from '@mui/material'
import React from 'react'

export function ChartCard(props: {
  title: string
  subtitle?: string
  children: React.ReactNode
  height?: number
  right?: React.ReactNode
}) {
  const { title, subtitle, children, height = 360, right } = props
  return (
    <Card
      elevation={0}
      sx={{
        border: '1px solid rgba(249,115,22,0.16)',
        borderRadius: 4,
        backgroundColor: 'rgba(255,255,255,0.95)',
      }}
    >
      <CardHeader
        title={<Typography sx={{ fontWeight: 700 }}>{title}</Typography>}
        subheader={subtitle}
        action={right}
        sx={{ pb: 1 }}
      />
      <Divider />
      <CardContent sx={{ height, display: 'flex', alignItems: 'center' }}>{children}</CardContent>
    </Card>
  )
}
