const NAME_TO_ISO2: Record<string, string> = {
  Japan: 'JP',
  Thailand: 'TH',
  Singapore: 'SG',
  Malaysia: 'MY',
  Australia: 'AU',
  Canada: 'CA',
  Germany: 'DE',
  France: 'FR',
  Italy: 'IT',
  Spain: 'ES',
  "United Kingdom": 'GB',
  "United States": 'US',
  USA: 'US',
  "South Korea": 'KR',
  Korea: 'KR',
  China: 'CN',
  India: 'IN',
  Myanmar: 'MM',
  Pakistan: 'PK',
  Bangladesh: 'BD',
  Nepal: 'NP',
  "Sri Lanka": 'LK',
  Vietnam: 'VN',
  Cambodia: 'KH',
  Laos: 'LA',
  Indonesia: 'ID',
  Philippines: 'PH',
  "New Zealand": 'NZ',
  Sweden: 'SE',
  Norway: 'NO',
  Denmark: 'DK',
  Finland: 'FI',
  Netherlands: 'NL',
  Belgium: 'BE',
  Switzerland: 'CH',
  Austria: 'AT',
  Ireland: 'IE',
}

function iso2ToFlagEmoji(iso2: string): string {
  const code = iso2.toUpperCase()
  if (!/^[A-Z]{2}$/.test(code)) return '🏳️'
  const first = 0x1f1e6 + (code.charCodeAt(0) - 65)
  const second = 0x1f1e6 + (code.charCodeAt(1) - 65)
  return String.fromCodePoint(first, second)
}

export function countryNameToFlag(countryName: string | undefined | null): string {
  if (!countryName) return '🏳️'
  const iso2 = NAME_TO_ISO2[countryName] || NAME_TO_ISO2[countryName.trim()]
  return iso2 ? iso2ToFlagEmoji(iso2) : '🌍'
}
