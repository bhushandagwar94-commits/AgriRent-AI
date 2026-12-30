import { useEffect, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { Sparkles, ThumbsUp, ThumbsDown, RotateCcw, Scale } from 'lucide-react'
import api from '../services/api'
import EquipmentCard from '../components/EquipmentCard'
import EquipmentCompareModal from '../components/EquipmentCompareModal'
import { AgriAuroraBackground } from '../components/AgriBackground'
import BlurText from '../components/reactbits/BlurText'
import { AnimatedBanner, FadeInSection, StaggerGrid, StaggerItem } from '../components/MotionPrimitives'
import { useLanguage } from '../context/LanguageContext'
import {
  ALL_CROPS,
  EQUIPMENT_CATEGORIES_BY_GROUP,
  FARMING_ACTIVITIES,
  INDIA_STATES_AND_DISTRICTS,
  REGIONAL_CROPS_BY_STATE,
} from '../data/indiaRegions'
import { acresToHectares, hectaresToAcres } from '../utils/formatters'
import { usePageSeo } from '../hooks/usePageSeo'

export default function RecommendPage() {
  const { lang, t } = useLanguage()
  const [searchParams] = useSearchParams()

  usePageSeo({
    title: 'AI Smart Equipment Finder & Machinery Recommendation | AgriRent AI',
    description:
      'Get AI-based agricultural equipment recommendations tailored to your crop, land size in acres or hectares, farming activity, and daily rental budget.',
    path: '/recommend',
  })
  const [step, setStep] = useState(0) // 0 = All fields, 1..3 = Guided steps
  const [form, setForm] = useState({
    state: searchParams.get('state') || 'Maharashtra',
    district: searchParams.get('district') || 'Wardha',
    village: '',
    crop_type: searchParams.get('crop') || 'Cotton',
    land_size_acres: searchParams.get('acres') || '3',
    land_unit: 'acres',
    farming_activity: searchParams.get('activity') || 'Land Preparation',
    equipment_category: searchParams.get('category') || 'all',
    soil_type: 'All',
    rental_days: '1',
    max_daily_budget: searchParams.get('budget') || '2000',
    start_date: '',
    end_date: '',
  })

  useEffect(() => {
    const crop = searchParams.get('crop')
    const acres = searchParams.get('acres')
    const activity = searchParams.get('activity')
    const budget = searchParams.get('budget')
    const category = searchParams.get('category')
    if (crop || acres || activity || budget || category) {
      setForm((p) => ({
        ...p,
        ...(crop ? { crop_type: crop } : {}),
        ...(acres ? { land_size_acres: acres } : {}),
        ...(activity ? { farming_activity: activity } : {}),
        ...(budget ? { max_daily_budget: budget } : {}),
        ...(category ? { equipment_category: category } : {}),
      }))
    }
  }, [searchParams])
  const [result, setResult] = useState(null)
  const [compareItems, setCompareItems] = useState([])
  const [showCompareModal, setShowCompareModal] = useState(false)
  const [feedbackMap, setFeedbackMap] = useState({})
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
        equipment_category: form.equipment_category === 'all' ? null : form.equipment_category,
        soil_type: form.soil_type === 'All' ? null : form.soil_type,
        rental_days: Number(form.rental_days) || 1,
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
      setFeedbackMap({})
    } catch (err) {
      setError(err.response?.data?.detail || t('recommend.error'))
    } finally {
      setLoading(false)
    }
  }

  const toggleCompareItem = (eq) => {
    setCompareItems((prev) => {
      if (prev.some((p) => p.id === eq.id)) return prev.filter((p) => p.id !== eq.id)
      if (prev.length >= 3) return [...prev.slice(1), eq]
      return [...prev, eq]
    })
  }

  const submitFeedback = async (equipmentId, feedbackType) => {
    try {
      await api.post('/api/recommendations/feedback', {
        recommendation_id: result?.recommendation_id || null,
        equipment_id: equipmentId,
        feedback_type: feedbackType,
      })
      setFeedbackMap((prev) => ({ ...prev, [equipmentId]: feedbackType }))
    } catch (err) {
      setError(err.response?.data?.detail || 'Could not save feedback. Please try again.')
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
        <div className="mb-5 flex flex-wrap items-center justify-between gap-2 border-b border-[#DDE7D5] pb-4">
          <div className="flex flex-wrap gap-2 text-xs font-semibold">
            {[
              { id: 0, label: 'All Steps' },
              { id: 1, label: '1. Location & Farm' },
              { id: 2, label: '2. Activity & Category' },
              { id: 3, label: '3. Budget & Dates' },
            ].map((s) => (
              <button
                key={s.id}
                type="button"
                onClick={() => setStep(s.id)}
                className={`rounded-full px-3 py-1 transition ${
                  step === s.id
                    ? 'bg-[#174B38] text-white'
                    : 'border border-[#DDE7D5] bg-[#FAFAF6] text-[#102C24] hover:bg-[#DDE7D5]'
                }`}
              >
                {s.label}
              </button>
            ))}
          </div>
          <span className="text-xs text-[#647067]">Guided Smart Equipment Finder</span>
        </div>

        <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
          {(step === 0 || step === 1) && (
            <>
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
            </>
          )}

          {(step === 0 || step === 2 || step === 3) && (
            <>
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
            <label className="agri-label">Equipment Category (Optional)</label>
            <select
              value={form.equipment_category}
              onChange={(e) => setForm((p) => ({ ...p, equipment_category: e.target.value }))}
              className="agri-input"
            >
              <option value="all">All Equipment Categories</option>
              {Object.keys(EQUIPMENT_CATEGORIES_BY_GROUP).map((grp) => (
                <option key={grp} value={grp}>{grp}</option>
              ))}
            </select>
          </div>

          <div>
            <label className="agri-label">Soil Type</label>
            <select
              value={form.soil_type}
              onChange={(e) => setForm((p) => ({ ...p, soil_type: e.target.value }))}
              className="agri-input"
            >
              <option value="All">Any Soil Type</option>
              <option value="Black Cotton Soil">Black Cotton Soil</option>
              <option value="Loamy Soil">Loamy Soil</option>
              <option value="Sandy Soil">Sandy Soil</option>
              <option value="Clayey Soil">Clayey Soil</option>
            </select>
          </div>

          <div>
            <label className="agri-label">Rental Duration (Days)</label>
            <input
              type="number"
              min="1"
              max="365"
              value={form.rental_days}
              onChange={(e) => setForm((p) => ({ ...p, rental_days: e.target.value }))}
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
            </>
          )}
        </div>

        <div className="mt-6 flex flex-wrap items-center justify-between gap-3">
          <div className="flex gap-2">
            {step > 0 && step < 3 && (
              <button
                type="button"
                onClick={() => setStep((s) => s + 1)}
                className="btn-outline px-4 text-sm"
              >
                Next Step &rarr;
              </button>
            )}
          </div>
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
            <div>
              <span>{result.message}</span>
              <p className="mt-0.5 text-[11px] text-[#647067]">
                Note: Match scores reflect content-based similarity to your inputs, not a model accuracy percentage.
              </p>
            </div>
            <span className="text-xs font-semibold">
              {t('recommend.evaluated', {
                evaluated: result.total_evaluated,
                eligible: result.total_eligible,
              })}
            </span>
          </div>

          {result.recommendations.length === 0 ? (
            <div className="mt-6 rounded-2xl border border-dashed border-[#D8D0C0] bg-white p-10 text-center text-sm text-slate-600">
              <p>{t('recommend.empty')}</p>
              <button
                type="button"
                onClick={() => {
                  setStep(0)
                  window.scrollTo({ top: 0, behavior: 'smooth' })
                }}
                className="mt-4 inline-flex items-center gap-1.5 rounded-xl border border-[#174B38] px-4 py-2 text-xs font-semibold text-[#174B38] hover:bg-[#EFF5EE]"
              >
                <RotateCcw className="h-3.5 w-3.5" />
                Modify Requirements &amp; Try Again
              </button>
            </div>
          ) : (
            <StaggerGrid className="mt-6 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
              {result.recommendations.map((rec) => (
                <StaggerItem key={rec.equipment.id}>
                  <div className="flex h-full flex-col gap-2">
                    <EquipmentCard
                      item={rec.equipment}
                      matchScore={rec.match_score}
                      reasons={rec.reasons}
                    />
                    <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-[#DDE7D5] bg-[#FAFAF6] px-3.5 py-2.5 text-xs text-[#202923]">
                      <span className="font-medium">
                        {feedbackMap[rec.equipment.id]
                          ? 'Thanks for your feedback!'
                          : 'Was this recommendation helpful?'}
                      </span>
                      <div className="flex shrink-0 items-center gap-1.5">
                        <button
                          type="button"
                          onClick={() => toggleCompareItem(rec.equipment)}
                          className={`inline-flex items-center gap-1 whitespace-nowrap rounded-lg px-2 py-1.5 font-semibold transition ${
                            compareItems.some((c) => c.id === rec.equipment.id)
                              ? 'bg-[#102C24] text-[#B7E36A]'
                              : 'border border-[#DDE7D5] bg-white text-[#102C24] hover:bg-[#EFF5EE]'
                          }`}
                        >
                          <Scale className="h-3.5 w-3.5 shrink-0" />
                          {compareItems.some((c) => c.id === rec.equipment.id) ? 'Selected' : 'Compare'}
                        </button>
                        <button
                          type="button"
                          onClick={() => submitFeedback(rec.equipment.id, 'helpful')}
                          className={`inline-flex items-center gap-1 whitespace-nowrap rounded-lg px-2.5 py-1.5 font-semibold transition ${
                            feedbackMap[rec.equipment.id] === 'helpful'
                              ? 'bg-[#174B38] text-white'
                              : 'border border-[#DDE7D5] bg-white text-[#174B38] hover:bg-[#EFF5EE]'
                          }`}
                        >
                          <ThumbsUp className="h-3.5 w-3.5 shrink-0" />
                          Helpful
                        </button>
                        <button
                          type="button"
                          onClick={() => submitFeedback(rec.equipment.id, 'not_helpful')}
                          className={`inline-flex items-center gap-1 whitespace-nowrap rounded-lg px-2.5 py-1.5 font-semibold transition ${
                            feedbackMap[rec.equipment.id] === 'not_helpful'
                              ? 'bg-amber-700 text-white'
                              : 'border border-[#DDE7D5] bg-white text-slate-600 hover:bg-slate-100'
                          }`}
                        >
                          <ThumbsDown className="h-3.5 w-3.5 shrink-0" />
                          Not Helpful
                        </button>
                      </div>
                    </div>
                  </div>
                </StaggerItem>
              ))}
            </StaggerGrid>
          )}
        </FadeInSection>
      )}

      {compareItems.length > 0 && (
        <div className="fixed bottom-20 left-3 right-20 z-40 flex flex-wrap items-center justify-between gap-2 rounded-2xl border border-[#DDE7D5] bg-[#102C24] px-3.5 py-2.5 text-sm text-white shadow-xl md:bottom-5 md:left-4 md:right-auto md:px-4">
          <span className="font-semibold text-[#B7E36A]">{compareItems.length}/3 selected</span>
          {compareItems.length >= 2 && (
            <button
              type="button"
              onClick={() => setShowCompareModal(true)}
              className="rounded-xl bg-[#B7E36A] px-3 py-1 text-xs font-bold text-[#102C24] hover:bg-[#C6EC82]"
            >
              Compare Now
            </button>
          )}
          <button
            type="button"
            onClick={() => setCompareItems([])}
            className="text-xs text-[#DDE7D5] hover:text-white"
          >
            Clear
          </button>
        </div>
      )}

      {showCompareModal && compareItems.length >= 2 && (
        <EquipmentCompareModal
          items={compareItems}
          onClose={() => setShowCompareModal(false)}
          onRemove={(removeId) => {
            setCompareItems((prev) => {
              const next = prev.filter((p) => p.id !== removeId)
              if (next.length < 2) setShowCompareModal(false)
              return next
            })
          }}
        />
      )}
    </div>
  )
}
