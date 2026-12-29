import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Sparkles, Search, Star, MapPin, Bookmark, CalendarCheck, UserCheck, LayoutDashboard } from 'lucide-react'
import api from '../services/api'
import { useAuth } from '../context/AuthContext'
import { useLanguage } from '../context/LanguageContext'
import EquipmentCard from '../components/EquipmentCard'
import DashboardShell from '../components/DashboardShell'
import CountUp from '../components/reactbits/CountUp'
import { INDIA_STATES_AND_DISTRICTS } from '../data/indiaRegions'
import { formatDateIN, formatINR } from '../utils/formatters'
import { AnimatedBanner, FadeInSection, StaggerGrid, StaggerItem } from '../components/MotionPrimitives'
import { usePageSeo } from '../hooks/usePageSeo'

const STATUS_BADGE = {
  pending: 'bg-amber-100 text-amber-800',
  approved: 'bg-green-100 text-green-800',
  rejected: 'bg-red-100 text-red-700',
  cancelled: 'bg-slate-200 text-slate-700',
  completed: 'bg-blue-100 text-blue-800',
}

export default function FarmerDashboard() {
  usePageSeo({
    title: 'Farmer Dashboard | AgriRent AI',
    description: 'Manage your agricultural equipment bookings and saved listings.',
    path: '/farmer',
    robots: 'noindex, nofollow',
  })
  const { user, refreshUser } = useAuth()
  const { t } = useLanguage()
  const [bookings, setBookings] = useState([])
  const [savedEquipment, setSavedEquipment] = useState([])
  const [loading, setLoading] = useState(true)
  const [reviewingId, setReviewingId] = useState(null)
  const [rating, setRating] = useState(5)
  const [comment, setComment] = useState('')
  const [message, setMessage] = useState('')
  const [activeTab, setActiveTab] = useState('overview')

  const fp = user?.farmer_profile
  const [profileForm, setProfileForm] = useState({
    full_name: user?.full_name || '',
    phone: user?.phone || '',
    village: fp?.village || '',
    taluka: fp?.taluka || '',
    district: fp?.district || 'Wardha',
    state: fp?.state || 'Maharashtra',
    pin_code: fp?.pin_code || '',
    farm_size_acres: fp?.farm_size_acres || '',
    primary_crops: fp?.primary_crops || '',
  })

  const loadData = () => {
    setLoading(true)
    Promise.all([api.get('/api/bookings/my'), api.get('/api/equipment/saved/my')])
      .then(([bkRes, svRes]) => {
        setBookings(bkRes.data || [])
        setSavedEquipment(svRes.data || [])
      })
      .catch(() => {})
      .finally(() => setLoading(false))
  }

  useEffect(() => {
    loadData()
  }, [])

  const handleCancel = async (bookingId) => {
    try {
      await api.patch(`/api/bookings/${bookingId}/cancel`)
      setMessage(t('farmerDash.cancelSuccess'))
      loadData()
    } catch (err) {
      setMessage(err.response?.data?.detail || t('farmerDash.cancelErr'))
    }
  }

  const handleUnsave = async (equipmentId) => {
    try {
      await api.delete(`/api/equipment/${equipmentId}/save`)
      setSavedEquipment((prev) => prev.filter((item) => item.id !== equipmentId))
    } catch {}
  }

  const handleReviewSubmit = async (e) => {
    e.preventDefault()
    try {
      await api.post('/api/reviews', {
        booking_id: reviewingId,
        rating: Number(rating),
        comment,
      })
      setReviewingId(null)
      setComment('')
      setRating(5)
      setMessage(t('farmerDash.reviewSuccess'))
      loadData()
    } catch (err) {
      setMessage(err.response?.data?.detail || t('farmerDash.reviewErr'))
    }
  }

  const handleProfileSave = async (e) => {
    e.preventDefault()
    try {
      await api.put('/api/auth/me', {
        ...profileForm,
        farm_size_acres: profileForm.farm_size_acres ? Number(profileForm.farm_size_acres) : null,
      })
      await refreshUser()
      setMessage(t('farmerDash.profileSuccess'))
    } catch (err) {
      setMessage(err.response?.data?.detail || t('farmerDash.profileErr'))
    }
  }

  const activeRentals = bookings.filter((b) => b.status === 'approved')

  const navItems = [
    { key: 'overview', label: t('nav.dashboard'), icon: LayoutDashboard },
    { key: 'bookings', label: t('farmerDash.myBookings', { count: bookings.length }), icon: CalendarCheck, badge: bookings.length },
    { key: 'saved', label: t('farmerDash.savedTitle', { count: savedEquipment.length }), icon: Bookmark, badge: savedEquipment.length },
    { key: 'profile', label: t('farmerDash.profileTitle'), icon: UserCheck },
  ]

  const locationText = [
    fp?.village || t('farmerDash.locationNotSet'),
    fp?.taluka,
    fp?.district,
    fp?.state,
  ]
    .filter(Boolean)
    .join(', ') + (fp?.pin_code ? ` - ${fp.pin_code}` : '')

  return (
    <DashboardShell
      title={t('farmerDash.welcome', { name: user?.full_name })}
      subtitle={
        <span className="inline-flex items-center gap-1.5">
          <MapPin className="h-4 w-4 text-[#B7E36A]" />
          {locationText}
        </span>
      }
      actions={
        <>
          <Link
            to="/recommend"
            className="btn-lime min-h-[42px] px-4 py-2 text-[14px]"
          >
            <Sparkles className="h-4 w-4" />
            {t('hero.aiBtn')}
          </Link>
          <Link
            to="/equipment"
            className="inline-flex min-h-[42px] items-center gap-1.5 rounded-xl border border-white/25 bg-white/10 px-4 py-2 text-[14px] font-semibold text-white transition hover:bg-white/20"
          >
            <Search className="h-4 w-4 text-[#B7E36A]" />
            {t('hero.findBtn')}
          </Link>
        </>
      }
      navItems={navItems}
      activeTab={activeTab}
      onTabChange={setActiveTab}
    >
      <AnimatedBanner show={Boolean(message)}>
        <div className="rounded-xl border border-green-200 bg-green-50 px-4 py-2.5 text-sm text-green-900">
          {message}
        </div>
      </AnimatedBanner>

      {activeTab === 'overview' && (
        <StaggerGrid className="grid gap-4 sm:grid-cols-3">
          <StaggerItem>
            <div className="agri-card rounded-2xl p-5">
              <div className="text-[14px] font-medium text-[#737D75]">
                {t('farmerDash.activeRentals', { count: activeRentals.length })}
              </div>
              <div className="mt-1 text-3xl font-extrabold text-[#174B38]">
                <CountUp to={activeRentals.length} duration={1.1} />
              </div>
            </div>
          </StaggerItem>
          <StaggerItem>
            <div className="agri-card rounded-2xl p-5">
              <div className="text-[14px] font-medium text-[#737D75]">
                {t('farmerDash.myBookings', { count: bookings.length })}
              </div>
              <div className="mt-1 text-3xl font-extrabold text-[#102C24]">
                <CountUp to={bookings.length} duration={1.1} />
              </div>
            </div>
          </StaggerItem>
          <StaggerItem>
            <div className="agri-card rounded-2xl p-5">
              <div className="text-[14px] font-medium text-[#737D75]">
                {t('farmerDash.savedTitle', { count: savedEquipment.length })}
              </div>
              <div className="mt-1 text-3xl font-extrabold text-[#102C24]">
                <CountUp to={savedEquipment.length} duration={1.1} />
              </div>
            </div>
          </StaggerItem>
        </StaggerGrid>
      )}

      {(activeTab === 'overview' || activeTab === 'bookings') && activeRentals.length > 0 && (
        <FadeInSection className="agri-card rounded-2xl p-6">
          <h2 className="text-[20px] font-bold">
            {t('farmerDash.activeRentals', { count: activeRentals.length })}
          </h2>
          <div className="mt-4 grid gap-4 sm:grid-cols-2">
            {activeRentals.map((b) => (
              <div key={b.id} className="rounded-xl border border-[#E3EAE3] bg-[#F8FAF7] p-4">
                <div className="flex items-center justify-between gap-2">
                  <Link to={`/equipment/${b.equipment_id}`} className="font-bold text-[#14532D] hover:underline">
                    {b.equipment_name}
                  </Link>
                  <span className="rounded-full bg-green-100 px-2.5 py-0.5 text-xs font-semibold text-green-800">
                    {t('farmerDash.status.approved')}
                  </span>
                </div>
                <p className="mt-1.5 text-xs text-[#647067]">
                  {formatDateIN(b.start_date)} – {formatDateIN(b.end_date)} ({b.total_days}d) •{' '}
                  <strong className="text-[#14532D]">{formatINR(b.total_cost)}</strong>
                </p>
                <p className="mt-1 text-xs text-[#647067]">
                  {t('detail.owner')}: {b.owner_name}
                </p>
              </div>
            ))}
          </div>
        </FadeInSection>
      )}

      {(activeTab === 'overview' || activeTab === 'bookings') && (
      <FadeInSection delay={0.05} className="agri-card rounded-2xl p-6">
        <h2 className="text-[20px] sm:text-[22px] font-bold">
          {t('farmerDash.myBookings', { count: bookings.length })}
        </h2>
        {loading ? (
          <p className="mt-4 text-[16px] text-[#647067]">{t('farmerDash.loadingBookings')}</p>
        ) : bookings.length === 0 ? (
          <p className="mt-4 text-[16px] text-[#647067]">{t('farmerDash.noBookings')}</p>
        ) : (
          <div className="mt-4 overflow-x-auto">
            <table className="w-full min-w-[600px] text-left text-[15px]">
              <thead className="border-b border-[#E3EAE3] text-[13px] uppercase text-[#647067]">
                <tr>
                  <th className="py-2.5 pr-4">{t('farmerDash.colEquipment')}</th>
                  <th className="py-2.5 pr-4">{t('farmerDash.colDates')}</th>
                  <th className="py-2.5 pr-4">{t('farmerDash.colCost')}</th>
                  <th className="py-2.5 pr-4">{t('farmerDash.colStatus')}</th>
                  <th className="py-2.5">{t('farmerDash.colActions')}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#EFF5EE]">
                {bookings.map((b) => (
                  <tr key={b.id}>
                    <td className="py-3.5 pr-4">
                      <Link to={`/equipment/${b.equipment_id}`} className="font-semibold text-[#14532D] hover:underline">
                        {b.equipment_name}
                      </Link>
                      <div className="text-xs text-[#647067]">{b.equipment_location}</div>
                    </td>
                    <td className="py-3.5 pr-4 text-xs text-[#647067]">
                      {formatDateIN(b.start_date)} – {formatDateIN(b.end_date)} ({b.total_days}d)
                    </td>
                    <td className="py-3.5 pr-4 font-semibold text-[#14532D]">
                      {formatINR(b.total_cost)}
                    </td>
                    <td className="py-3.5 pr-4">
                      <span className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${STATUS_BADGE[b.status] || 'bg-slate-100'}`}>
                        {t(`farmerDash.status.${b.status}`, { defaultValue: b.status })}
                      </span>
                      {b.owner_response_note && (
                        <div className="mt-1 text-xs text-[#647067]">{b.owner_response_note}</div>
                      )}
                    </td>
                    <td className="py-3.5">
                      {b.status === 'pending' && (
                        <button
                          type="button"
                          onClick={() => handleCancel(b.id)}
                          className="rounded-lg border border-red-200 px-2.5 py-1 text-xs font-medium text-red-700 hover:bg-red-50"
                        >
                          {t('farmerDash.cancelBtn')}
                        </button>
                      )}
                      {b.status === 'completed' && !b.has_review && (
                        <button
                          type="button"
                          onClick={() => setReviewingId(b.id)}
                          className="inline-flex items-center gap-1 rounded-lg border border-amber-300 bg-amber-50 px-2.5 py-1 text-xs font-medium text-amber-800 hover:bg-amber-100"
                        >
                          <Star className="h-3.5 w-3.5" />
                          {t('farmerDash.leaveReview')}
                        </button>
                      )}
                      {b.has_review && <span className="text-xs text-[#647067]">{t('farmerDash.reviewed')}</span>}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {reviewingId && (
          <form onSubmit={handleReviewSubmit} className="mt-6 rounded-xl border border-amber-200 bg-amber-50/50 p-4 space-y-3">
            <h3 className="text-sm font-semibold text-[#14532D]">{t('farmerDash.submitReviewTitle')}</h3>
            <div className="flex items-center gap-3">
              <label className="text-xs font-medium text-[#17231B]">{t('farmerDash.ratingLabel')}</label>
              <select
                value={rating}
                onChange={(e) => setRating(e.target.value)}
                className="rounded-lg border border-[#D1DDD1] bg-white px-2.5 py-1 text-sm"
              >
                {[5, 4, 3, 2, 1].map((n) => (
                  <option key={n} value={n}>{n}</option>
                ))}
              </select>
            </div>
            <textarea
              required
              minLength={5}
              rows={2}
              value={comment}
              onChange={(e) => setComment(e.target.value)}
              placeholder={t('farmerDash.reviewPlaceholder')}
              className="agri-input min-h-[72px]"
            />
            <div className="flex gap-2">
              <button type="submit" className="btn-primary min-h-[36px] px-4 py-1.5 text-xs">
                {t('farmerDash.submitReviewBtn')}
              </button>
              <button type="button" onClick={() => setReviewingId(null)} className="btn-outline min-h-[36px] px-3 py-1.5 text-xs">
                {t('farmerDash.cancelBtn')}
              </button>
            </div>
          </form>
        )}
      </FadeInSection>
      )}

      {(activeTab === 'overview' || activeTab === 'saved') && (
      <section className="agri-card rounded-2xl p-6">
        <h2 className="flex items-center gap-2 text-[20px] font-bold">
          <Bookmark className="h-5 w-5 text-[#EAB308]" />
          {t('farmerDash.savedTitle', { count: savedEquipment.length })}
        </h2>
        {savedEquipment.length === 0 ? (
          <p className="mt-3 text-[15px] text-[#647067]">{t('farmerDash.noSaved')}</p>
        ) : (
          <div className="mt-4 grid gap-6 sm:grid-cols-2">
            {savedEquipment.map((item) => (
              <EquipmentCard
                key={item.id}
                item={item}
                isSaved
                onToggleSave={(id) => handleUnsave(id)}
              />
            ))}
          </div>
        )}
      </section>
      )}

      {(activeTab === 'overview' || activeTab === 'profile') && (
      <section className="agri-card rounded-2xl p-6">
        <h2 className="text-[20px] font-bold">{t('farmerDash.profileTitle')}</h2>
        <form onSubmit={handleProfileSave} className="mt-4 grid gap-4 sm:grid-cols-3">
          <input
            value={profileForm.full_name}
            onChange={(e) => setProfileForm((p) => ({ ...p, full_name: e.target.value }))}
            placeholder={t('auth.fullName')}
            className="agri-input"
          />
          <input
            value={profileForm.phone}
            onChange={(e) => setProfileForm((p) => ({ ...p, phone: e.target.value }))}
            placeholder={t('auth.phone')}
            className="agri-input"
          />
          <select
            value={profileForm.state}
            onChange={(e) => setProfileForm((p) => ({ ...p, state: e.target.value, district: '' }))}
            className="agri-input"
          >
            {Object.keys(INDIA_STATES_AND_DISTRICTS).map((s) => (
              <option key={s} value={s}>{s}</option>
            ))}
          </select>
          <input
            value={profileForm.district}
            onChange={(e) => setProfileForm((p) => ({ ...p, district: e.target.value }))}
            placeholder={t('home.districtLabel')}
            className="agri-input"
          />
          <input
            value={profileForm.taluka}
            onChange={(e) => setProfileForm((p) => ({ ...p, taluka: e.target.value }))}
            placeholder={t('home.talukaLabel')}
            className="agri-input"
          />
          <input
            value={profileForm.village}
            onChange={(e) => setProfileForm((p) => ({ ...p, village: e.target.value }))}
            placeholder={t('auth.village')}
            className="agri-input"
          />
          <input
            value={profileForm.pin_code}
            maxLength={6}
            onChange={(e) => setProfileForm((p) => ({ ...p, pin_code: e.target.value }))}
            placeholder={t('auth.pinCode')}
            className="agri-input"
          />
          <input
            type="number"
            step="0.5"
            value={profileForm.farm_size_acres}
            onChange={(e) => setProfileForm((p) => ({ ...p, farm_size_acres: e.target.value }))}
            placeholder={t('auth.farmSize')}
            className="agri-input"
          />
          <input
            value={profileForm.primary_crops}
            onChange={(e) => setProfileForm((p) => ({ ...p, primary_crops: e.target.value }))}
            placeholder={t('auth.primaryCrops')}
            className="agri-input"
          />
          <button
            type="submit"
            className="btn-primary sm:col-span-3 sm:w-fit"
          >
            {t('farmerDash.saveProfile')}
          </button>
        </form>
      </section>
      )}
    </DashboardShell>
  )
}
