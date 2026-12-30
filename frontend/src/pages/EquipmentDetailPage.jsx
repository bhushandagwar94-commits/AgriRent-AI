import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { MapPin, Star, CheckCircle2, XCircle, Calendar } from 'lucide-react'
import api from '../services/api'
import { useAuth } from '../context/AuthContext'
import { useLanguage } from '../context/LanguageContext'
import { formatDateIN, formatINR } from '../utils/formatters'
import SpringCheck from '../components/reactbits/SpringCheck'
import BookingCalendar from '../components/BookingCalendar'
import RentalCostExplainer from '../components/RentalCostExplainer'
import { AnimatedBanner, FadeInSection } from '../components/MotionPrimitives'
import { usePageSeo } from '../hooks/usePageSeo'

export default function EquipmentDetailPage() {
  const { id } = useParams()
  const { user } = useAuth()
  const { t, getLocalizedField } = useLanguage()
  const navigate = useNavigate()

  const [item, setItem] = useState(null)

  usePageSeo({
    title: item
      ? `${item.name} Rental in ${item.district || ''}, ${item.state || 'India'} | AgriRent AI`
      : 'Equipment Rental Details & Cost Calculator | AgriRent AI',
    description: item
      ? `Rent ${item.name} (${item.category || 'Farm Machinery'}) in ${item.district}, ${item.state} at ₹${item.rental_price_per_day}/day. Check availability calendar and Rent vs. Own cost comparison.`
      : 'Check equipment rental availability, daily rates, and Rent vs. Own cost comparison on AgriRent AI.',
    path: `/equipment/${id}`,
  })
  const [activeImage, setActiveImage] = useState('')
  const [reviews, setReviews] = useState([])
  const [loading, setLoading] = useState(true)

  const [startDate, setStartDate] = useState('')
  const [endDate, setEndDate] = useState('')
  const [backendEstimate, setBackendEstimate] = useState(null)
  const [withOperator, setWithOperator] = useState(false)
  const [notes, setNotes] = useState('')
  const [bookingError, setBookingError] = useState('')
  const [bookingSuccess, setBookingSuccess] = useState('')
  const [submitting, setSubmitting] = useState(false)

  useEffect(() => {
    Promise.all([
      api.get(`/api/equipment/${id}`),
      api.get(`/api/equipment/${id}/reviews`),
    ])
      .then(([eqRes, revRes]) => {
        setItem(eqRes.data)
        setActiveImage(eqRes.data?.image_url || '/images/equipment/tractor.jpg')
        setReviews(revRes.data || [])
      })
      .catch(() => setItem(null))
      .finally(() => setLoading(false))
  }, [id])

  const computeDays = () => {
    if (!startDate || !endDate) return 0
    const s = new Date(startDate)
    const e = new Date(endDate)
    if (e < s) return 0
    return Math.floor((e - s) / (1000 * 60 * 60 * 24)) + 1
  }

  const totalDays = computeDays()
  const estimatedCost = backendEstimate
    ? backendEstimate.estimated_total
    : item
      ? totalDays * Number(item.rental_price_per_day)
      : 0

  useEffect(() => {
    if (!id || !startDate || !endDate || endDate < startDate) {
      setBackendEstimate(null)
      return
    }
    api
      .get('/api/bookings/estimate', {
        params: { equipment_id: Number(id), start_date: startDate, end_date: endDate },
      })
      .then(({ data }) => setBackendEstimate(data))
      .catch(() => setBackendEstimate(null))
  }, [id, startDate, endDate])

  const handleBooking = async (e) => {
    e.preventDefault()
    setBookingError('')
    setBookingSuccess('')

    if (!user) {
      navigate('/login')
      return
    }
    if (user.role !== 'farmer') {
      setBookingError(t('detail.onlyFarmerErr'))
      return
    }
    if (totalDays < 1) {
      setBookingError(t('detail.invalidDatesErr'))
      return
    }

    setSubmitting(true)
    try {
      await api.post('/api/bookings', {
        equipment_id: Number(id),
        start_date: startDate,
        end_date: endDate,
        with_operator: withOperator,
        booking_type: item?.service_based ? 'service' : 'rental',
        notes: notes || null,
      })
      setBookingSuccess(t('detail.bookingSuccess'))
      setNotes('')
    } catch (err) {
      setBookingError(err.response?.data?.detail || t('detail.bookingError'))
    } finally {
      setSubmitting(false)
    }
  }

  if (loading) {
    return <div className="mx-auto max-w-5xl px-4 py-12 text-sm text-slate-500">{t('detail.loading')}</div>
  }
  if (!item) {
    return (
      <div className="mx-auto max-w-5xl px-4 py-12 text-center">
        <p className="text-slate-600">{t('detail.notFound')}</p>
        <Link to="/equipment" className="mt-4 inline-block text-sm font-semibold text-[#15803D]">
          {t('detail.back')}
        </Link>
      </div>
    )
  }

  const displayName = getLocalizedField(item, 'name')
  const displayDesc = getLocalizedField(item, 'description')
  const allPhotos = Array.from(
    new Set([item.image_url, ...(item.gallery_images || [])].filter(Boolean))
  )
  const mainPhoto = activeImage || allPhotos[0] || '/images/equipment/tractor.jpg'

  return (
    <div className="mx-auto max-w-6xl px-3 py-6 sm:px-6 sm:py-10 lg:px-8">
      <Link to="/equipment" className="text-[15px] font-semibold text-[#174B38] hover:underline">
        &larr; {t('detail.back')}
      </Link>

      <div className="mt-4 grid gap-8 lg:grid-cols-3">
        <div className="lg:col-span-2 space-y-6">
          <div className="agri-card overflow-hidden rounded-2xl">
            <div className="aspect-[16/10] w-full overflow-hidden bg-[#DDE7D5]">
              <img
                src={mainPhoto}
                alt={`${displayName} – ${item.category}`}
                className="h-full w-full object-cover"
                onError={(e) => {
                  e.currentTarget.src = '/images/equipment/tractor.jpg'
                }}
              />
            </div>
            {allPhotos.length > 1 && (
              <div className="flex gap-2 overflow-x-auto border-t border-[#DDE7D5] bg-[#F5F3E9] p-3">
                {allPhotos.map((photoUrl, idx) => (
                  <button
                    key={photoUrl + idx}
                    type="button"
                    onClick={() => setActiveImage(photoUrl)}
                    className={`h-16 w-24 shrink-0 overflow-hidden rounded-lg border-2 transition ${
                      mainPhoto === photoUrl ? 'border-[#102C24]' : 'border-transparent opacity-75 hover:opacity-100'
                    }`}
                  >
                    <img
                      src={photoUrl}
                      alt={`${displayName} thumbnail ${idx + 1}`}
                      loading="lazy"
                      className="h-full w-full object-cover"
                    />
                  </button>
                ))}
              </div>
            )}
            <div className="p-4 sm:p-6">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="rounded-full bg-[#102C24] px-3 py-1 text-xs font-semibold text-[#B7E36A]">
                  {t(`categoryGroups.${item.category_group}`, { defaultValue: item.category })} • {item.category}
                </span>
                <span className={`inline-flex items-center gap-1 text-xs font-semibold ${item.is_available ? 'text-[#174B38]' : 'text-red-700'}`}>
                  {item.is_available ? <CheckCircle2 className="h-4 w-4" /> : <XCircle className="h-4 w-4" />}
                  {item.is_available ? t('detail.availableForRent') : t('detail.currentlyUnavailable')}
                </span>
              </div>

              <h1 className="mt-3 text-[24px] sm:text-[34px] font-extrabold leading-snug">{displayName}</h1>
              <p className="mt-1.5 flex items-center gap-1.5 text-[15px] text-[#737D75]">
                <MapPin className="h-4 w-4 text-[#174B38]" />
                {item.village}
                {item.taluka && item.taluka !== item.village ? `, ${item.taluka}` : ''}, {item.district}, {item.state}
              </p>

              <p className="mt-4 text-[16px] text-[#202923] leading-relaxed">{displayDesc}</p>

              <div className="mt-6 grid gap-4 rounded-xl bg-[#F5F3E9] border border-[#DDE7D5] p-5 sm:grid-cols-3">
                <div>
                  <span className="text-[14px] text-[#737D75]">{t('detail.dailyPrice')}</span>
                  <p className="text-xl font-extrabold text-[#102C24]">
                    {formatINR(item.rental_price_per_day)} {t('card.perDay')}
                  </p>
                </div>
                <div>
                  <span className="text-[14px] text-[#737D75]">{t('detail.landCapacity')}</span>
                  <p className="text-[17px] font-semibold text-[#202923]">
                    {item.min_land_size} – {item.max_land_capacity} {item.capacity_unit || 'acres/day'}
                  </p>
                </div>
                <div>
                  <span className="text-[14px] text-[#737D75]">{t('detail.avgRating')}</span>
                  <p className="flex items-center gap-1 text-[17px] font-semibold text-[#202923]">
                    <Star className="h-4 w-4 fill-[#B7E36A] text-[#174B38]" />
                    {item.average_rating ? `${item.average_rating} / 5 (${item.review_count})` : t('detail.noReviews')}
                  </p>
                </div>
              </div>

              <div className="mt-5 grid gap-4 sm:grid-cols-2">
                <div>
                  <h3 className="text-xs font-semibold uppercase tracking-wide text-[#647067]">
                    {t('detail.supportedCrops')}
                  </h3>
                  <div className="mt-2 flex flex-wrap gap-1.5">
                    {item.supported_crops.map((c) => (
                      <span key={c} className="rounded-md bg-[#EFF5EE] px-2.5 py-1 text-xs font-medium text-[#14532D] border border-[#E3EAE3]">
                        {t(`crops.${c}`, { defaultValue: c })}
                      </span>
                    ))}
                  </div>
                </div>
                <div>
                  <h3 className="text-xs font-semibold uppercase tracking-wide text-[#647067]">
                    {t('detail.supportedActivities')}
                  </h3>
                  <div className="mt-2 flex flex-wrap gap-1.5">
                    {item.supported_activities.map((a) => (
                      <span key={a} className="rounded-md bg-[#F8FAF7] border border-[#E3EAE3] px-2.5 py-1 text-xs font-medium text-[#17231B]">
                        {t(`activities.${a}`, { defaultValue: a })}
                      </span>
                    ))}
                  </div>
                </div>
              </div>

              {item.is_demo && (
                <div className="mt-4 rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-[14px] text-amber-900">
                  Note: This is a sample catalog listing for showcase purposes and does not represent verified real-world owner availability.
                </div>
              )}

              {item.owner && (
                <div className="mt-6 border-t border-[#E3EAE3] pt-4 text-[15px] text-[#17231B]">
                  <strong>{t('detail.owner')}:</strong> {item.owner.full_name}
                  {item.owner.business_name ? ` (${item.owner.business_name})` : ''}
                  {item.owner.phone ? ` • ${t('detail.contactOwner')}: ${item.owner.phone}` : ''}
                </div>
              )}
            </div>
          </div>

          <RentalCostExplainer item={item} selectedDays={totalDays} />

          <FadeInSection className="agri-card rounded-2xl p-6">
            <h2 className="text-[20px] font-bold">{t('detail.farmerReviews', { count: reviews.length })}</h2>
            {reviews.length === 0 ? (
              <p className="mt-3 text-[15px] text-[#647067]">{t('detail.noReviewsYet')}</p>
            ) : (
              <div className="mt-4 space-y-4">
                {reviews.map((r) => (
                  <div key={r.id} className="border-b border-[#EFF5EE] pb-4 last:border-0 last:pb-0">
                    <div className="flex items-center justify-between">
                      <span className="text-[15px] font-semibold text-[#14532D]">{r.farmer_name}</span>
                      <span className="inline-flex items-center gap-1 text-xs font-semibold text-[#17231B]">
                        <Star className="h-3.5 w-3.5 fill-[#EAB308] text-[#EAB308]" />
                        {r.rating} / 5
                      </span>
                    </div>
                    <p className="mt-1 text-[15px] text-[#647067]">{r.comment}</p>
                    <p className="mt-1 text-xs text-[#647067]">{formatDateIN(r.created_at)}</p>
                  </div>
                ))}
              </div>
            )}
          </FadeInSection>
        </div>

        <div>
          <FadeInSection delay={0.1} className="agri-card rounded-2xl p-4 sm:p-6 lg:sticky lg:top-24">
            <h2 className="flex items-center gap-2 text-[20px] font-bold">
              <Calendar className="h-5 w-5 text-[#16A34A]" />
              {t('detail.bookingTitle')}
            </h2>
            <p className="mt-1 text-[14px] text-[#647067]">{t('detail.bookingSub')}</p>

            <AnimatedBanner show={Boolean(bookingError)}>
              <div className="mt-4 rounded-xl border border-red-200 bg-red-50 px-3.5 py-2.5 text-sm text-red-700">
                {bookingError}
              </div>
            </AnimatedBanner>
            <AnimatedBanner show={Boolean(bookingSuccess)}>
              <div className="mt-4 rounded-xl border border-green-200 bg-green-50 px-3.5 py-2.5 text-sm text-green-800">
                {bookingSuccess}{' '}
                <Link to="/farmer" className="font-semibold underline">
                  {t('detail.goToDashboard')}
                </Link>
              </div>
            </AnimatedBanner>

            <form onSubmit={handleBooking} className="mt-5 space-y-4">
              <div id="booking-calendar">
                <BookingCalendar
                  equipmentId={Number(id)}
                  startDate={startDate}
                  endDate={endDate}
                  onSelectRange={(s, e) => {
                    setStartDate(s)
                    setEndDate(e)
                  }}
                />
              </div>
              <div>
                <label className="agri-label">{t('detail.startDate')}</label>
                <input
                  type="date"
                  required
                  min={new Date().toISOString().split('T')[0]}
                  value={startDate}
                  onChange={(e) => setStartDate(e.target.value)}
                  className="agri-input"
                />
              </div>
              <div>
                <label className="agri-label">{t('detail.endDate')}</label>
                <input
                  type="date"
                  required
                  min={startDate || new Date().toISOString().split('T')[0]}
                  value={endDate}
                  onChange={(e) => setEndDate(e.target.value)}
                  className="agri-input"
                />
              </div>
              {item.operator_available && (
                <div className="rounded-xl border border-[#DDE7D5] bg-[#F5F3E9] px-3.5 py-2.5">
                  <SpringCheck
                    label="Request with Operator"
                    checked={withOperator}
                    onChange={(next) => setWithOperator(next)}
                    color="#102C24"
                    fillColor="#174B38"
                    checkColor="#B7E36A"
                    boxSize={22}
                    boxRadius={6}
                    fontSize={14}
                    strike="none"
                    doneOpacity={1}
                  />
                </div>
              )}
              {item.service_based && (
                <div className="rounded-xl border border-amber-200 bg-amber-50 px-3.5 py-2.5 text-[13px] text-amber-900">
                  Service-based booking: operated by authorized personnel in compliance with local regulations.
                </div>
              )}
              <div>
                <label className="agri-label">{t('detail.notes')}</label>
                <textarea
                  rows={2}
                  value={notes}
                  onChange={(e) => setNotes(e.target.value)}
                  placeholder={t('detail.notesPlaceholder')}
                  className="agri-input min-h-[72px]"
                />
              </div>

              {totalDays > 0 ? (
                <div className="rounded-xl border border-[#DDE7D5] bg-[#DDE7D5]/55 p-3.5 text-sm text-[#102C24] space-y-1">
                  <div className="flex justify-between">
                    <span>{t('detail.dailyPrice')}:</span>
                    <span>{formatINR(item.rental_price_per_day)}</span>
                  </div>
                  <div className="flex justify-between">
                    <span>{t('detail.duration')}:</span>
                    <span>{t('detail.days', { count: totalDays })}</span>
                  </div>
                  <div className="flex justify-between border-t border-[#174B38]/15 pt-2 text-[15px] font-bold">
                    <span>{t('detail.totalCost')}:</span>
                    <span>{formatINR(estimatedCost)}</span>
                  </div>
                  <p className="pt-1 text-[11px] text-[#647067]">
                    Estimate based on listed owner rate; final quotation confirmed upon owner approval.
                  </p>
                </div>
              ) : (
                <div className="rounded-xl border border-[#DDE7D5] bg-[#FAFAF6] p-3 text-xs text-[#202923] space-y-1">
                  <div className="font-semibold text-[#102C24]">Quick Rental Cost Estimate</div>
                  <div className="flex justify-between">
                    <span>1 Day / Unit ({item.pricing_unit}):</span>
                    <span className="font-bold">{formatINR(item.rental_price_per_day)}</span>
                  </div>
                  <div className="flex justify-between">
                    <span>3 Days Estimate:</span>
                    <span className="font-bold">{formatINR(Number(item.rental_price_per_day) * 3)}</span>
                  </div>
                  <div className="flex justify-between">
                    <span>7 Days Estimate:</span>
                    <span className="font-bold">{formatINR(Number(item.rental_price_per_day) * 7)}</span>
                  </div>
                  <p className="pt-1 text-[11px] text-[#737D75]">
                    Actual quotation may vary if operator or transport charges are agreed with the owner.
                  </p>
                </div>
              )}

              <AnimatedBanner show={Boolean(bookingError)}>
                <div className="rounded-xl border border-red-200 bg-red-50 px-3.5 py-2.5 text-sm font-medium text-red-700">
                  {bookingError}
                </div>
              </AnimatedBanner>
              <AnimatedBanner show={Boolean(bookingSuccess)}>
                <div className="rounded-xl border border-green-200 bg-green-50 px-3.5 py-2.5 text-sm font-medium text-green-800">
                  {bookingSuccess}{' '}
                  <Link to="/farmer" className="font-semibold underline">
                    {t('detail.goToDashboard')}
                  </Link>
                </div>
              </AnimatedBanner>

              <button
                type="submit"
                disabled={submitting || !item.is_available}
                className="btn-lime w-full text-[16px] disabled:opacity-50"
              >
                {!item.is_available
                  ? t('detail.unavailableBtn')
                  : submitting
                    ? t('detail.submitting')
                    : user
                      ? t('detail.confirmBooking')
                      : t('detail.loginToBook')}
              </button>
            </form>
          </FadeInSection>
        </div>
      </div>
    </div>
  )
}
