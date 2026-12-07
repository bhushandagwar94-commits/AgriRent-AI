import { useState } from 'react'
import { Sparkles } from 'lucide-react'
import api from '../services/api'
import EquipmentCard from '../components/EquipmentCard'
import { AgriAuroraBackground } from '../components/AgriBackground'
import BlurText from '../components/reactbits/BlurText'
import { AnimatedBanner, FadeInSection, StaggerGrid, StaggerItem } from '../components/MotionPrimitives'
import { useLanguage } from '../context/LanguageContext'
import {
  ALL_CROPS,
  FARMING_ACTIVITIES,
  INDIA_STATES_AND_DISTRICTS,
  REGIONAL_CROPS_BY_STATE,
} from '../data/indiaRegions'
import { acresToHectares, hectaresToAcres } from '../utils/formatters'

export default function RecommendPage() {
  const { lang, t } = useLanguage()
  const [form, setForm] = useState({
    state: 'Maharashtra',
    district: 'Wardha',
    village: '',
    crop_type: 'Cotton',
    land_size_acres: '3',
    land_unit: 'acres',
    farming_activity: 'Land Preparation',
    max_daily_budget: '2000',
    start_date: '',
    end_date: '',
  })
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    setLoading(true)
    try {
      const payload = {
        crop_type: form.crop_type,
        land_size_acres: Number(form.land_size_acres),
        land_unit: form.land_unit,
        farming_activity: form.farming_activity,
        max_daily_budget: Number(form.max_daily_budget),
        village: form.village || null,
        district: form.district || null,
        state: form.state || null,
        start_date: form.start_date || null,
        end_date: form.end_date || null,
        lang,
      }
      const { data } = await api.post('/api/recommendations', payload)
      setResult(data)
    } catch (err) {
      setError(err.response?.data?.detail || t('recommend.error'))
    } finally {
      setLoading(false)
    }
  }

  const districts = INDIA_STATES_AND_DISTRICTS[form.state] || []
  const regionalSuggestions = REGIONAL_CROPS_BY_STATE[form.state] || []
  const convertedValue =
    form.land_unit === 'acres'
      ? `${acresToHectares(form.land_size_acres)} ${t('recommend.hectares')}`
      : `${hectaresToAcres(form.land_size_acres)} ${t('recommend.acres')}`

  return (
    <div className="mx-auto max-w-7xl px-4 py-10 sm:px-6 lg:px-8">
      <div className="relative overflow-hidden rounded-3xl bg-[#102C24] p-7 sm:p-9 text-white shadow-md">
        <AgriAuroraBackground />
        <div className="relative z-10 max-w-3xl">
          <span className="inline-flex items-center gap-1.5 rounded-full border border-[#B7E36A]/35 bg-[#174B38]/90 px-3.5 py-1 text-[13px] font-semibold text-[#B7E36A]">
            <Sparkles className="h-4 w-4" />
            {t('recommend.badge')}
          </span>
          <h1 className="mt-3 text-[34px] sm:text-[40px] font-extrabold text-white">
            <BlurText
              key={t('recommend.title')}
              text={t('recommend.title')}
              animateBy="words"
              direction="bottom"
              delay={35}
              stepDuration={0.32}
              blur={5}
              distance={18}
              trigger="load"
            />
          </h1>
          <p className="mt-2 text-[16px] sm:text-[17px] text-[#DDE7D5]">{t('recommend.subtitle')}</p>
        </div>
      </div>

      <form onSubmit={handleSubmit} className="agri-card mt-8 rounded-2xl p-6">
        <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
          <div>
            <label className="agri-label">{t('recommend.state')}</label>
            <select
              value={form.state}
              onChange={(e) => setForm((p) => ({ ...p, state: e.target.value, district: '' }))}
              className="agri-input"
            >
              <option value="">{t('recommend.anyState')}</option>
              {Object.keys(INDIA_STATES_AND_DISTRICTS).map((s) => (
                <option key={s} value={s}>{s}</option>
              ))}
            </select>
          </div>

          <div>
            <label className="agri-label">{t('recommend.district')}</label>
            {districts.length > 0 ? (
              <select
                value={form.district}
                onChange={(e) => setForm((p) => ({ ...p, district: e.target.value }))}
                className="agri-input"
              >
                <option value="">{t('recommend.anyDistrict', { state: form.state })}</option>
                {districts.map((d) => (
                  <option key={d} value={d}>{d}</option>
                ))}
              </select>
            ) : (
              <input
                type="text"
                value={form.district}
                onChange={(e) => setForm((p) => ({ ...p, district: e.target.value }))}
                placeholder={t('recommend.district')}
                className="agri-input"
              />
            )}
          </div>

          <div>
            <label className="agri-label">{t('recommend.selectCrop')}</label>
            <select
              value={form.crop_type}
              onChange={(e) => setForm((p) => ({ ...p, crop_type: e.target.value }))}
              className="agri-input"
            >
              {ALL_CROPS.map((c) => (
                <option key={c} value={c}>{t(`crops.${c}`, { defaultValue: c })}</option>
              ))}
            </select>
            {regionalSuggestions.length > 0 && (
              <p className="mt-1.5 text-[12px] text-[#647067]">
                {t('recommend.commonInState', { state: form.state })}{' '}
                {regionalSuggestions.map((c) => t(`crops.${c}`, { defaultValue: c })).join(', ')}
              </p>
            )}
          </div>

          <div>
            <label className="agri-label">{t('recommend.activity')}</label>
            <select
              value={form.farming_activity}
              onChange={(e) => setForm((p) => ({ ...p, farming_activity: e.target.value }))}
              className="agri-input"
            >
              {FARMING_ACTIVITIES.map((a) => (
                <option key={a} value={a}>{t(`activities.${a}`, { defaultValue: a })}</option>
              ))}
            </select>
          </div>

          <div>
            <div className="flex items-center justify-between mb-1.5">
              <label className="text-[15px] font-semibold text-[#17231B]">{t('recommend.landSize')}</label>
              <select
                value={form.land_unit}
                onChange={(e) => setForm((p) => ({ ...p, land_unit: e.target.value }))}
                className="rounded-lg border border-[#D1DDD1] bg-white px-2 py-0.5 text-[12px] font-semibold text-[#14532D]"
              >
                <option value="acres">{t('recommend.acres')}</option>
                <option value="hectares">{t('recommend.hectares')}</option>
              </select>
            </div>
            <input
              type="number"
              step="0.5"
              min="0.5"
              required
              value={form.land_size_acres}
              onChange={(e) => setForm((p) => ({ ...p, land_size_acres: e.target.value }))}
              className="agri-input"
            />
            <p className="mt-1.5 text-[12px] text-[#647067]">≈ {convertedValue}</p>
          </div>

          <div>
            <label className="agri-label">{t('recommend.maxBudget')}</label>
            <input
              type="number"
              min="100"
              required
              value={form.max_daily_budget}
              onChange={(e) => setForm((p) => ({ ...p, max_daily_budget: e.target.value }))}
              className="agri-input"
            />
          </div>

          <div>
            <label className="agri-label">{t('recommend.startDate')}</label>
            <input
              type="date"
              min={new Date().toISOString().split('T')[0]}
              value={form.start_date}
              onChange={(e) => setForm((p) => ({ ...p, start_date: e.target.value }))}
              className="agri-input"
            />
          </div>

          <div>
            <label className="agri-label">{t('recommend.endDate')}</label>
            <input
              type="date"
              min={form.start_date || new Date().toISOString().split('T')[0]}
              value={form.end_date}
              onChange={(e) => setForm((p) => ({ ...p, end_date: e.target.value }))}
              className="agri-input"
            />
          </div>
        </div>

        <div className="mt-6 flex justify-end">
          <button
            type="submit"
            disabled={loading}
            className="btn-lime px-7 text-[16px] disabled:opacity-60"
          >
            <Sparkles className="h-4 w-4" />
            {loading ? t('recommend.analyzing') : t('recommend.submitBtn')}
          </button>
        </div>
      </form>

      <AnimatedBanner show={Boolean(error)}>
        <div className="mt-6 rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          {error}
        </div>
      </AnimatedBanner>

      {result && (
        <FadeInSection className="mt-10">
          <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-[#DDE7D5] bg-[#DDE7D5]/60 px-4 py-3 text-sm text-[#102C24]">
            <span>{result.message}</span>
            <span className="text-xs font-semibold">
              {t('recommend.evaluated', {
                evaluated: result.total_evaluated,
                eligible: result.total_eligible,
              })}
            </span>
          </div>

          {result.recommendations.length === 0 ? (
            <div className="mt-6 rounded-2xl border border-dashed border-[#D8D0C0] bg-white p-10 text-center text-sm text-slate-500">
              {t('recommend.empty')}
            </div>
          ) : (
            <StaggerGrid className="mt-6 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
              {result.recommendations.map((rec) => (
                <StaggerItem key={rec.equipment.id}>
                  <EquipmentCard
                    item={rec.equipment}
                    matchScore={rec.match_score}
                    reasons={rec.reasons}
                  />
                </StaggerItem>
              ))}
            </StaggerGrid>
          )}
        </FadeInSection>
      )}
    </div>
  )
}
