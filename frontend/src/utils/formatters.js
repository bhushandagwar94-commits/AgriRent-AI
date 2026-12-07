export function formatINR(amount) {
  const num = Number(amount || 0)
  return `₹${num.toLocaleString('en-IN')}`
}

export function formatDateIN(dateValue) {
  if (!dateValue) return ''
  const str = String(dateValue).slice(0, 10)
  const parts = str.split('-')
  if (parts.length === 3 && parts[0].length === 4) {
    return `${parts[2]}-${parts[1]}-${parts[0]}`
  }
  const d = new Date(dateValue)
  if (Number.isNaN(d.getTime())) return String(dateValue)
  const dd = String(d.getDate()).padStart(2, '0')
  const mm = String(d.getMonth() + 1).padStart(2, '0')
  const yyyy = d.getFullYear()
  return `${dd}-${mm}-${yyyy}`
}

export function acresToHectares(acres) {
  return (Number(acres || 0) * 0.404686).toFixed(2)
}

export function hectaresToAcres(hectares) {
  return (Number(hectares || 0) * 2.47105).toFixed(2)
}

