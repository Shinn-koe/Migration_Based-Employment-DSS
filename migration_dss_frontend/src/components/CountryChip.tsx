import { Chip } from '@mui/material'
import { countryNameToFlag } from '@/utils/flags'

export function CountryChip(props: { country: string; size?: 'small' | 'medium' }) {
  const { country, size = 'small' } = props
  return (
    <Chip
      size={size}
      variant="outlined"
      label={`${countryNameToFlag(country)} ${country}`}
      sx={{ borderRadius: 999, backgroundColor: '#fff' }}
    />
  )
}
