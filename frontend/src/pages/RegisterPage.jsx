import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { useLanguage } from '../context/LanguageContext'
import { INDIA_STATES_AND_DISTRICTS } from '../data/indiaRegions'
import { usePageSeo } from '../hooks/usePageSeo'

export default function RegisterPage() {
  usePageSeo({
    title: 'Register | AgriRent AI',
    description: 'Create an AgriRent AI Farmer or Equipment Owner account.',
    path: '/register',
    robots: 'noindex, nofollow',
  })
  const { register } = useAuth()
  const { t } = useLanguage()
  const navigate = useNavigate()
  const [form, setForm] = useState({
    full_name: '',
    email: '',
    phone: '',
    password: '',
    role: 'farmer',
    state: 'Maharashtra',
    district: 'Wardha',
    taluka: '',
    village: '',
    pin_code: '',
    farm_size_acres: '',
    primary_crops: '',
    business_name: '',
    is_chc: false,
    address: '',
  })
  const [error, setError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  const handleChange = (e) => {
    const { name, value, type, checked } = e.target
    setForm((prev) => ({
      ...prev,
      [name]: type === 'checkbox' ? checked : value,
      ...(name === 'state' ? { district: INDIA_STATES_AND_DISTRICTS[value]?.[0] || '' } : {}),
    }))
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    setSubmitting(true)
    try {
      const payload = {
        full_name: form.full_name,
        email: form.email,
        phone: form.phone || null,
        password: form.password,
        role: form.role,
        village: form.village || null,
        taluka: form.taluka || null,
        district: form.district || null,
        state: form.state || null,
        pin_code: form.pin_code || null,
      }
      if (form.role === 'farmer') {
        payload.farm_size_acres = form.farm_size_acres ? Number(form.farm_size_acres) : null
        payload.primary_crops = form.primary_crops || null
      } else {
        payload.business_name = form.business_name || null
        payload.is_chc = Boolean(form.is_chc)
        payload.address = form.address || null
      }
      const user = await register(payload)
      navigate(user.role === 'owner' ? '/owner' : '/farmer')
    } catch (err) {
      setError(err.response?.data?.detail || t('auth.registerError'))
    } finally {
      setSubmitting(false)
    }
  }

  const districts = INDIA_STATES_AND_DISTRICTS[form.state] || []

  return (
    <div className="mx-auto max-w-2xl px-3 py-8 sm:px-6 sm:py-12">
      <div className="agri-card rounded-2xl p-5 sm:p-8">
        <h1 className="text-[28px] sm:text-[32px] font-bold">{t('auth.registerTitle')}</h1>
        <p className="mt-1.5 text-[15px] text-[#647067]">{t('auth.registerSub')}</p>

        {error && (
          <div className="mt-4 rounded-xl border border-red-200 bg-red-50 px-3.5 py-2.5 text-sm text-red-700">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="mt-6 space-y-5">
          <div className="grid grid-cols-2 gap-3">
            {[
              { key: 'farmer', label: t('auth.roleFarmer') },
              { key: 'owner', label: t('auth.roleOwner') },
            ].map((r) => (
              <button
                key={r.key}
                type="button"
                onClick={() => setForm((p) => ({ ...p, role: r.key }))}
                className={`min-h-[44px] rounded-xl border py-2.5 text-[15px] font-semibold transition ${
                  form.role === r.key
                    ? 'border-[#102C24] bg-[#102C24] text-[#B7E36A]'
                    : 'border-[#DDE7D5] bg-white text-[#737D75] hover:bg-[#F5F3E9]'
                }`}
              >
                {r.label}
              </button>
            ))}
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="agri-label">{t('auth.fullName')}</label>
              <input
                name="full_name"
                required
                value={form.full_name}
                onChange={handleChange}
                className="agri-input"
              />
            </div>
            <div>
              <label className="agri-label">{t('auth.phone')}</label>
              <input
                name="phone"
                value={form.phone}
                onChange={handleChange}
                className="agri-input"
              />
            </div>
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="agri-label">{t('auth.email')}</label>
              <input
                type="email"
                name="email"
                required
                value={form.email}
                onChange={handleChange}
                className="agri-input"
              />
            </div>
            <div>
              <label className="agri-label">{t('auth.passwordMin')}</label>
              <input
                type="password"
                name="password"
                minLength={6}
                required
                value={form.password}
                onChange={handleChange}
                className="agri-input"
              />
            </div>
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="agri-label">{t('home.stateLabel')}</label>
              <select
                name="state"
                value={form.state}
                onChange={handleChange}
                className="agri-input"
              >
                {Object.keys(INDIA_STATES_AND_DISTRICTS).map((s) => (
                  <option key={s} value={s}>{s}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="agri-label">{t('home.districtLabel')}</label>
              {districts.length > 0 ? (
                <select
                  name="district"
                  value={form.district}
                  onChange={handleChange}
                  className="agri-input"
                >
                  {districts.map((d) => (
                    <option key={d} value={d}>{d}</option>
                  ))}
                </select>
              ) : (
                <input
                  name="district"
                  value={form.district}
                  onChange={handleChange}
                  className="agri-input"
                />
              )}
            </div>
          </div>

          <div className="grid gap-4 sm:grid-cols-3">
            <div>
              <label className="agri-label">{t('home.talukaLabel')}</label>
              <input
                name="taluka"
                value={form.taluka}
                onChange={handleChange}
                className="agri-input"
              />
            </div>
            <div>
              <label className="agri-label">{t('auth.village')}</label>
              <input
                name="village"
                value={form.village}
                onChange={handleChange}
                className="agri-input"
              />
            </div>
            <div>
              <label className="agri-label">{t('auth.pinCode')}</label>
              <input
                name="pin_code"
                maxLength={6}
                placeholder="442104"
                value={form.pin_code}
                onChange={handleChange}
                className="agri-input"
              />
            </div>
          </div>

          {form.role === 'farmer' ? (
            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label className="agri-label">{t('auth.farmSize')}</label>
                <input
                  type="number"
                  step="0.5"
                  min="0.1"
                  name="farm_size_acres"
                  value={form.farm_size_acres}
                  onChange={handleChange}
                  placeholder="3.5"
                  className="agri-input"
                />
              </div>
              <div>
                <label className="agri-label">{t('auth.primaryCrops')}</label>
                <input
                  name="primary_crops"
                  value={form.primary_crops}
                  onChange={handleChange}
                  className="agri-input"
                />
              </div>
            </div>
          ) : (
            <div className="space-y-4">
              <div className="grid gap-4 sm:grid-cols-2">
                <div>
                  <label className="agri-label">{t('auth.businessName')}</label>
                  <input
                    name="business_name"
                    value={form.business_name}
                    onChange={handleChange}
                    className="agri-input"
                  />
                </div>
                <div>
                  <label className="agri-label">{t('auth.address')}</label>
                  <input
                    name="address"
                    value={form.address}
                    onChange={handleChange}
                    className="agri-input"
                  />
                </div>
              </div>
              <label className="flex items-center gap-2.5 text-[15px] text-[#17231B]">
                <input
                  type="checkbox"
                  name="is_chc"
                  checked={form.is_chc}
                  onChange={handleChange}
                  className="h-4 w-4 accent-[#14532D]"
                />
                {t('auth.isChc')}
              </label>
            </div>
          )}

          <button
            type="submit"
            disabled={submitting}
            className="btn-lime w-full text-[16px] disabled:opacity-60"
          >
            {submitting ? t('auth.creatingAccount') : t('auth.registerBtn')}
          </button>
        </form>

        <p className="mt-6 text-center text-[15px] text-[#737D75]">
          {t('auth.alreadyRegistered')}{' '}
          <Link to="/login" className="font-semibold text-[#174B38] hover:underline">
            {t('auth.signInLink')}
          </Link>
        </p>
      </div>
    </div>
  )
}
