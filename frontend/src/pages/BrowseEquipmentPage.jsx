import { useEffect, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { MapPin, Search, LayoutGrid, Map, Scale, X, Camera } from 'lucide-react'
import api from '../services/api'
import EquipmentCard from '../components/EquipmentCard'
import EquipmentCompareModal from '../components/EquipmentCompareModal'
import IndiaAvailabilityMap from '../components/IndiaAvailabilityMap'
import { AgriParticlesBackground } from '../components/AgriBackground'
import { EquipmentCardSkeleton, FadeInSection, StaggerGrid, StaggerItem } from '../components/MotionPrimitives'
import { useAuth } from '../context/AuthContext'
import { useLanguage } from '../context/LanguageContext'
import {
  ALL_CROPS,
  EQUIPMENT_CATEGORIES_BY_GROUP,
  FARMING_ACTIVITIES,
  INDIA_STATES_AND_DISTRICTS,
} from '../data/indiaRegions'
import { formatINR } from '../utils/formatters'
import { usePageSeo } from '../hooks/usePageSeo'

export default function BrowseEquipmentPage() {
  const { user } = useAuth()
  const { t, getLocalizedField } = useLanguage()
  const [searchParams] = useSearchParams()

  usePageSeo({
    title: 'Browse Farm Machinery & Tractor Rentals in India | AgriRent AI',
    description:
      'Search verified agricultural equipment rentals by state, district, crop, and daily budget across India — tractors, rotavators, sprayers, harvesters, and irrigation pumps.',
    path: '/equipment',
  })

  const [items, setItems] = useState([])
  const [savedIds, setSavedIds] = useState(new Set())
  const [total, setTotal] = useState(0)
  const [page, setPage] = useState(1)
  const [totalPages, setTotalPages] = useState(1)
  const [loading, setLoading] = useState(true)
  const [viewMode, setViewMode] = useState('grid')
  const [compareItems, setCompareItems] = useState([])
  const [showCompareModal, setShowCompareModal] = useState(false)
  const [showPhotoModal, setShowPhotoModal] = useState(false)
  const [photoPreview, setPhotoPreview] = useState('')
  const [photoResult, setPhotoResult] = useState('')
  const [photoLoading, setPhotoLoading] = useState(false)

  const [filters, setFilters] = useState({
    search: searchParams.get('search') || '',
    state: searchParams.get('state') || '',
    district: searchParams.get('district') || '',
    taluka: searchParams.get('taluka') || '',
    village: searchParams.get('village') || '',
    category_group: searchParams.get('category_group') || '',
    category: searchParams.get('category') || '',
    crop: searchParams.get('crop') || '',
    activity: searchParams.get('activity') || '',
    budget_tier: searchParams.get('budget_tier') || '',
    pricing_unit: searchParams.get('pricing_unit') || '',
    operator_available: false,
    min_price: '',
    max_price: '',
    min_capacity: '',
    available_only: false,
    sort_by: 'recent',
  })

  const loadSaved = () => {
    if (user?.role !== 'farmer') return
    api
      .get('/api/equipment/saved/my')
      .then(({ data }) => setSavedIds(new Set((data || []).map((x) => x.id))))
      .catch(() => {})
  }

  const loadEquipment = async (targetPage = page, activeFilters = filters) => {
    setLoading(true)
    try {
      const params = { page: targetPage, page_size: 9, sort_by: activeFilters.sort_by || 'recent' }
      if (activeFilters.search) params.search = activeFilters.search
      if (activeFilters.state) params.state = activeFilters.state
      if (activeFilters.district) params.district = activeFilters.district
      if (activeFilters.taluka) params.taluka = activeFilters.taluka
      if (activeFilters.village) params.village = activeFilters.village
      if (activeFilters.category_group) params.category_group = activeFilters.category_group
      if (activeFilters.category) params.category = activeFilters.category
      if (activeFilters.crop) params.crop = activeFilters.crop
      if (activeFilters.activity) params.activity = activeFilters.activity
      if (activeFilters.budget_tier) params.budget_tier = activeFilters.budget_tier
      if (activeFilters.pricing_unit) params.pricing_unit = activeFilters.pricing_unit
      if (activeFilters.operator_available) params.operator_available = true
      if (activeFilters.min_price) params.min_price = activeFilters.min_price
      if (activeFilters.max_price) params.max_price = activeFilters.max_price
      if (activeFilters.min_capacity) params.min_capacity = activeFilters.min_capacity
      if (activeFilters.available_only) params.available_only = true

      const { data } = await api.get('/api/equipment', { params })
      setItems(data.items || [])
      setTotal(data.total || 0)
      setTotalPages(data.total_pages || 1)
    } catch {
      setItems([])
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadEquipment(page)
  }, [page])

  useEffect(() => {
    loadSaved()
  }, [user])

  const handlePhotoIdentify = async (e) => {
    const file = e.target.files?.[0]
    if (!file) return
    setPhotoPreview(URL.createObjectURL(file))
    setPhotoLoading(true)
    setPhotoResult('')
    try {
      const fd = new FormData()
      fd.append('file', file)
      const { data } = await api.post('/api/assistant/identify-image?lang=en', fd)
      setPhotoResult(data.message || 'Image recognition model is not configured.')
    } catch (err) {
      setPhotoResult(err.response?.data?.detail || 'Invalid image or upload error.')
    } finally {
      setPhotoLoading(false)
    }
  }

  const toggleCompareItem = (eq) => {
    setCompareItems((prev) => {
      if (prev.some((p) => p.id === eq.id)) {
        return prev.filter((p) => p.id !== eq.id)
      }
      if (prev.length >= 3) {
        return [...prev.slice(1), eq]
      }
      return [...prev, eq]
    })
  }

  const handleToggleSave = async (equipmentId, currentlySaved) => {
    if (!user || user.role !== 'farmer') return
    try {
      if (currentlySaved) {
        await api.delete(`/api/equipment/${equipmentId}/save`)
        setSavedIds((prev) => {
          const next = new Set(prev)
          next.delete(equipmentId)
          return next
        })
      } else {
        await api.post(`/api/equipment/${equipmentId}/save`)
        setSavedIds((prev) => new Set(prev).add(equipmentId))
      }
    } catch {}
  }

  const handleFilterSubmit = (e) => {
    e.preventDefault()
    if (page !== 1) setPage(1)
    else loadEquipment(1, filters)
  }

  const resetFilters = () => {
    const empty = {
      search: '',
      state: '',
      district: '',
      taluka: '',
      village: '',
      category_group: '',
      category: '',
      crop: '',
      activity: '',
      budget_tier: '',
      pricing_unit: '',
      operator_available: false,
      min_price: '',
      max_price: '',
      min_capacity: '',
      available_only: false,
      sort_by: 'recent',
    }
    setFilters(empty)
    setPage(1)
    loadEquipment(1, empty)
  }

  const districtOptions = filters.state ? INDIA_STATES_AND_DISTRICTS[filters.state] || [] : []
  const categoryOptions = filters.category_group
    ? EQUIPMENT_CATEGORIES_BY_GROUP[filters.category_group] || []
    : Object.values(EQUIPMENT_CATEGORIES_BY_GROUP).flat()

  const groupedByRegion = items.reduce((acc, item) => {
    const key = `${item.district}, ${item.state}`
    if (!acc[key]) acc[key] = []
    acc[key].push(item)
    return acc
  }, {})

  return (
    <div className="mx-auto max-w-7xl px-4 py-10 sm:px-6 lg:px-8">
      <div className="relative overflow-hidden rounded-3xl bg-[#102C24] p-6 sm:p-8 text-white shadow-md">
        <AgriParticlesBackground />
        <div className="relative z-10 flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-[32px] sm:text-[40px] font-extrabold text-white">{t('browse.title')}</h1>
            <p className="mt-1.5 text-[16px] text-[#DDE7D5]">{t('browse.subtitle')}</p>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <button
              type="button"
              onClick={() => setShowPhotoModal(true)}
              className="inline-flex items-center gap-1.5 rounded-xl border border-[#B7E36A]/40 bg-[#174B38] px-3.5 py-2 text-[13px] font-semibold text-white transition hover:bg-[#1e5c45]"
            >
              <Camera className="h-4 w-4 text-[#B7E36A]" />
              Identify by Photo
            </button>
            <Link
              to="/catalog"
              className="inline-flex min-h-[40px] items-center rounded-xl border border-white/25 bg-white/10 px-3.5 py-2 text-[14px] font-semibold text-white transition hover:bg-white/20"
            >
              Master Catalogue (1,000+)
            </Link>
            <span className="text-[15px] font-semibold text-[#B7E36A]">
              {t('browse.listingsCount', { count: total })}
            </span>
            <div className="flex rounded-xl border border-white/15 bg-[#174B38] p-1">
              <button
                type="button"
                onClick={() => setViewMode('grid')}
                className={`inline-flex items-center gap-1.5 rounded-lg px-3.5 py-1.5 text-[14px] font-semibold transition ${
                  viewMode === 'grid' ? 'bg-[#B7E36A] text-[#102C24]' : 'text-[#DDE7D5] hover:text-white'
                }`}
              >
                <LayoutGrid className="h-4 w-4" /> {t('browse.gridView')}
              </button>
              <button
                type="button"
                onClick={() => setViewMode('region')}
                className={`inline-flex items-center gap-1.5 rounded-lg px-3.5 py-1.5 text-[14px] font-semibold transition ${
                  viewMode === 'region' ? 'bg-[#B7E36A] text-[#102C24]' : 'text-[#DDE7D5] hover:text-white'
                }`}
              >
                <Map className="h-4 w-4" /> {t('browse.regionView')}
              </button>
            </div>
          </div>
        </div>
      </div>

      <form
        onSubmit={handleFilterSubmit}
        className="agri-card mt-6 grid gap-3.5 rounded-2xl p-5 sm:grid-cols-2 lg:grid-cols-4"
      >
        <div className="relative">
          <Search className="absolute left-3.5 top-3.5 h-4 w-4 text-[#647067]" />
          <input
            type="text"
            placeholder={t('browse.searchPlaceholder')}
            value={filters.search}
            onChange={(e) => setFilters((p) => ({ ...p, search: e.target.value }))}
            className="agri-input pl-10"
          />
        </div>

        <select
          value={filters.state}
          onChange={(e) => setFilters((p) => ({ ...p, state: e.target.value, district: '' }))}
          className="agri-input"
        >
          <option value="">{t('home.allStates')}</option>
          {Object.keys(INDIA_STATES_AND_DISTRICTS).map((s) => (
            <option key={s} value={s}>{s}</option>
          ))}
        </select>

        {districtOptions.length > 0 ? (
          <select
            value={filters.district}
            onChange={(e) => setFilters((p) => ({ ...p, district: e.target.value }))}
            className="agri-input"
          >
            <option value="">{t('home.allDistricts')}</option>
            {districtOptions.map((d) => (
              <option key={d} value={d}>{d}</option>
            ))}
          </select>
        ) : (
          <input
            type="text"
            placeholder={t('home.districtLabel')}
            value={filters.district}
            onChange={(e) => setFilters((p) => ({ ...p, district: e.target.value }))}
            className="agri-input"
          />
        )}

        <input
          type="text"
          placeholder={t('home.talukaLabel')}
          value={filters.taluka}
          onChange={(e) => setFilters((p) => ({ ...p, taluka: e.target.value }))}
          className="agri-input"
        />

        <input
          type="text"
          placeholder={t('browse.villagePlaceholder')}
          value={filters.village}
          onChange={(e) => setFilters((p) => ({ ...p, village: e.target.value }))}
          className="agri-input"
        />

        <select
          value={filters.budget_tier}
          onChange={(e) => setFilters((p) => ({ ...p, budget_tier: e.target.value }))}
          className="agri-input"
        >
          <option value="">{t('browse.budgetAll')}</option>
          <option value="low">{t('browse.budgetLow')}</option>
          <option value="medium">{t('browse.budgetMedium')}</option>
          <option value="heavy">{t('browse.budgetHeavy')}</option>
        </select>

        <select
          value={filters.pricing_unit}
          onChange={(e) => setFilters((p) => ({ ...p, pricing_unit: e.target.value }))}
          className="agri-input"
        >
          <option value="">{t('browse.unitAll')}</option>
          <option value="per_hour">{t('browse.unit_per_hour')}</option>
          <option value="per_day">{t('browse.unit_per_day')}</option>
          <option value="per_week">{t('browse.unit_per_week')}</option>
          <option value="per_month">{t('browse.unit_per_month')}</option>
          <option value="per_service">{t('browse.unit_per_service')}</option>
        </select>

        <select
          value={filters.category_group}
          onChange={(e) =>
            setFilters((p) => ({ ...p, category_group: e.target.value, category: '' }))
          }
          className="agri-input"
        >
          <option value="">{t('browse.allGroups')}</option>
          {Object.keys(EQUIPMENT_CATEGORIES_BY_GROUP).map((g) => (
            <option key={g} value={g}>{t(`categoryGroups.${g}`, { defaultValue: g })}</option>
          ))}
        </select>

        <select
          value={filters.category}
          onChange={(e) => setFilters((p) => ({ ...p, category: e.target.value }))}
          className="agri-input"
        >
          <option value="">{t('browse.allTypes')}</option>
          {categoryOptions.map((c) => (
            <option key={c} value={c}>{c}</option>
          ))}
        </select>

        <select
          value={filters.crop}
          onChange={(e) => setFilters((p) => ({ ...p, crop: e.target.value }))}
          className="agri-input"
        >
          <option value="">{t('browse.allCrops')}</option>
          {ALL_CROPS.map((c) => (
            <option key={c} value={c}>{t(`crops.${c}`, { defaultValue: c })}</option>
          ))}
        </select>

        <select
          value={filters.activity}
          onChange={(e) => setFilters((p) => ({ ...p, activity: e.target.value }))}
          className="agri-input"
        >
          <option value="">{t('browse.allActivities')}</option>
          {FARMING_ACTIVITIES.map((a) => (
            <option key={a} value={a}>{t(`activities.${a}`, { defaultValue: a })}</option>
          ))}
        </select>

        <input
          type="number"
          min="0"
          placeholder={t('browse.minPrice')}
          value={filters.min_price}
          onChange={(e) => setFilters((p) => ({ ...p, min_price: e.target.value }))}
          className="agri-input"
        />

        <input
          type="number"
          min="1"
          placeholder={t('browse.maxPrice')}
          value={filters.max_price}
          onChange={(e) => setFilters((p) => ({ ...p, max_price: e.target.value }))}
          className="agri-input"
        />

        <input
          type="number"
          step="0.5"
          min="0.5"
          placeholder={t('browse.minCapacity')}
          value={filters.min_capacity}
          onChange={(e) => setFilters((p) => ({ ...p, min_capacity: e.target.value }))}
          className="agri-input"
        />

        <select
          value={filters.sort_by}
          onChange={(e) => setFilters((p) => ({ ...p, sort_by: e.target.value }))}
          className="rounded-lg border border-[#D8D0C0] bg-[#FAF8F5] px-3 py-2 text-sm font-medium"
        >
          <option value="recent">{t('browse.sortRecent')}</option>
          <option value="price_asc">{t('browse.sortPriceAsc')}</option>
          <option value="price_desc">{t('browse.sortPriceDesc')}</option>
          <option value="relevance">{t('browse.sortRelevance')}</option>
        </select>

        <label className="flex items-center gap-2 rounded-lg border border-[#E8E2D5] bg-[#FAF8F5] px-3 py-2 text-[15px] text-slate-700">
          <input
            type="checkbox"
            checked={filters.available_only}
            onChange={(e) => setFilters((p) => ({ ...p, available_only: e.target.checked }))}
            className="h-4 w-4 accent-[#143326]"
          />
          {t('browse.availableOnly')}
        </label>

        <label className="flex items-center gap-2 rounded-lg border border-[#E8E2D5] bg-[#FAF8F5] px-3 py-2 text-[15px] text-slate-700">
          <input
            type="checkbox"
            checked={filters.operator_available}
            onChange={(e) => setFilters((p) => ({ ...p, operator_available: e.target.checked }))}
            className="h-4 w-4 accent-[#143326]"
          />
          {t('browse.operatorOnly')}
        </label>

        <div className="flex gap-2.5 lg:col-span-2 justify-end">
          <button
            type="button"
            onClick={resetFilters}
            className="btn-outline"
          >
            {t('browse.reset')}
          </button>
          <button
            type="submit"
            className="btn-primary"
          >
            {t('browse.applyFilters')}
          </button>
        </div>
      </form>

      {loading ? (
        <div className="mt-8 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
          {Array.from({ length: 6 }).map((_, idx) => (
            <EquipmentCardSkeleton key={idx} />
          ))}
        </div>
      ) : items.length === 0 ? (
        <FadeInSection className="mt-10 rounded-2xl border border-dashed border-[#D8D0C0] bg-white p-10 text-center text-sm text-slate-500">
          {t('browse.empty')}
        </FadeInSection>
      ) : viewMode === 'grid' ? (
        <StaggerGrid className="mt-8 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
          {items.map((item) => {
            const isCompared = compareItems.some((c) => c.id === item.id)
            return (
              <StaggerItem key={item.id}>
                <div className="flex h-full flex-col gap-2">
                  <EquipmentCard
                    item={item}
                    isSaved={savedIds.has(item.id)}
                    onToggleSave={user?.role === 'farmer' ? handleToggleSave : null}
                  />
                  <button
                    type="button"
                    onClick={() => toggleCompareItem(item)}
                    className={`inline-flex items-center justify-center gap-1.5 rounded-xl border px-3 py-1.5 text-xs font-semibold transition ${
                      isCompared
                        ? 'border-[#174B38] bg-[#DDE7D5] text-[#102C24]'
                        : 'border-[#DDE7D5] bg-white text-[#174B38] hover:bg-[#F5F3E9]'
                    }`}
                  >
                    <Scale className="h-3.5 w-3.5" />
                    {isCompared ? 'Selected for Compare' : '+ Compare (up to 3)'}
                  </button>
                </div>
              </StaggerItem>
            )
          })}
        </StaggerGrid>
      ) : (
        <IndiaAvailabilityMap
          onSelectStateFilter={(st) => {
            const next = { ...filters, state: st, district: '' }
            setFilters(next)
            setViewMode('grid')
            setPage(1)
            loadEquipment(1, next)
          }}
        />
      )}

      {totalPages > 1 && (
        <div className="mt-8 flex items-center justify-center gap-3">
          <button
            type="button"
            disabled={page <= 1}
            onClick={() => setPage((p) => p - 1)}
            className="rounded-lg border border-[#D8D0C0] bg-white px-3 py-1.5 text-sm disabled:opacity-40"
          >
            {t('browse.prev')}
          </button>
          <span className="text-sm text-slate-600">
            {t('browse.pageOf', { page, totalPages })}
          </span>
          <button
            type="button"
            disabled={page >= totalPages}
            onClick={() => setPage((p) => p + 1)}
            className="rounded-lg border border-[#D8D0C0] bg-white px-3 py-1.5 text-sm disabled:opacity-40"
          >
            {t('browse.next')}
          </button>
        </div>
      )}
      {compareItems.length > 0 && (
        <div className="fixed bottom-20 left-3 right-20 z-40 flex flex-wrap items-center justify-between gap-2 rounded-2xl border border-[#DDE7D5] bg-[#102C24] px-3.5 py-2.5 text-sm text-white shadow-xl md:bottom-5 md:left-4 md:right-auto md:px-4">
          <span className="font-semibold text-[#B7E36A]">
            {compareItems.length}/3 selected
          </span>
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
      {showPhotoModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
          <div className="w-full max-w-lg rounded-2xl border border-[#DDE7D5] bg-white p-6 shadow-2xl">
            <div className="flex items-center justify-between border-b border-[#DDE7D5] pb-3">
              <h2 className="flex items-center gap-2 text-lg font-bold text-[#102C24]">
                <Camera className="h-5 w-5 text-[#174B38]" />
                Equipment Photo Identification (Future-Ready)
              </h2>
              <button
                type="button"
                onClick={() => setShowPhotoModal(false)}
                className="rounded-lg p-1.5 text-slate-500 hover:bg-slate-100"
              >
                <X className="h-5 w-5" />
              </button>
            </div>
            <p className="mt-3 text-xs text-[#647067]">
              Upload a JPG, PNG, or WEBP photo (max 5 MB). Note: Because the repository currently has only ~1 reference image per category (41 static images total), automated vision classification is deferred until a multi-sample labelled dataset is collected.
            </p>
            <div className="mt-4">
              <input
                type="file"
                accept=".jpg,.jpeg,.png,.webp"
                onChange={handlePhotoIdentify}
                className="text-sm text-[#202923]"
              />
            </div>
            {photoPreview && (
              <img
                src={photoPreview}
                alt="Uploaded equipment preview"
                className="mt-3 h-40 w-full rounded-xl object-cover border border-[#DDE7D5]"
              />
            )}
            {photoLoading && (
              <p className="mt-3 text-xs text-[#737D75]">Validating image...</p>
            )}
            {photoResult && (
              <div className="mt-3 rounded-xl border border-amber-200 bg-amber-50 p-3 text-xs text-amber-900">
                {photoResult}
              </div>
            )}
            <div className="mt-4">
              <div className="text-xs font-semibold text-[#102C24] mb-2">
                Select a category to browse matching equipment:
              </div>
              <div className="flex flex-wrap gap-1.5">
                {Object.keys(EQUIPMENT_CATEGORIES_BY_GROUP).slice(0, 6).map((grp) => (
                  <button
                    key={grp}
                    type="button"
                    onClick={() => {
                      const next = { ...filters, category_group: grp }
                      setFilters(next)
                      setShowPhotoModal(false)
                      setViewMode('grid')
                      setPage(1)
                      loadEquipment(1, next)
                    }}
                    className="rounded-full border border-[#DDE7D5] bg-[#FAFAF6] px-3 py-1 text-xs font-semibold text-[#174B38] hover:bg-[#DDE7D5]"
                  >
                    {grp}
                  </button>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
