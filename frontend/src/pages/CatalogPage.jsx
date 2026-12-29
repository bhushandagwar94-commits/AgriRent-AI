import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { BookOpen, Search, Wrench } from 'lucide-react'
import { motion } from 'framer-motion'
import api from '../services/api'
import { useLanguage } from '../context/LanguageContext'
import SpotlightCard from '../components/reactbits/SpotlightCard'
import GlareHover from '../components/reactbits/GlareHover'
import { EASE_SMOOTH, EquipmentCardSkeleton, FadeInSection, StaggerGrid, StaggerItem } from '../components/MotionPrimitives'
import { usePageSeo } from '../hooks/usePageSeo'

export default function CatalogPage() {
  const { lang, t, getLocalizedField } = useLanguage()

  usePageSeo({
    title: 'Agricultural Equipment Reference Catalogue (1,052+ Models) | AgriRent AI',
    description:
      'Explore technical specifications, horsepower, and crop compatibility across 1,052+ Indian agricultural machinery models in our reference catalogue.',
    path: '/catalog',
  })
  const [categories, setCategories] = useState([])
  const [totalItems, setTotalItems] = useState(0)
  const [items, setItems] = useState([])
  const [total, setTotal] = useState(0)
  const [page, setPage] = useState(1)
  const [totalPages, setTotalPages] = useState(1)
  const [loading, setLoading] = useState(true)

  const [filters, setFilters] = useState({
    search: '',
    category: '',
    subcategory: '',
    brand: '',
    fuel_type: '',
    engine_type: '',
    min_hp: '',
    max_hp: '',
  })

  useEffect(() => {
    api
      .get('/api/catalog/categories')
      .then(({ data }) => {
        setCategories(data.categories || [])
        setTotalItems(data.total_items || 0)
      })
      .catch(() => {})
  }, [])

  const loadCatalog = async (targetPage = page, active = filters) => {
    setLoading(true)
    try {
      const params = { page: targetPage, page_size: 18 }
      if (active.search) params.search = active.search
      if (active.category) params.category = active.category
      if (active.subcategory) params.subcategory = active.subcategory
      if (active.brand) params.brand = active.brand
      if (active.fuel_type) params.fuel_type = active.fuel_type
      if (active.engine_type) params.engine_type = active.engine_type
      if (active.min_hp) params.min_hp = active.min_hp
      if (active.max_hp) params.max_hp = active.max_hp

      const { data } = await api.get('/api/catalog', { params })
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
    loadCatalog(page)
  }, [page])

  const selectedCatObj = categories.find((c) => c.name === filters.category)
  const subcategories = selectedCatObj ? selectedCatObj.subcategories : []

  const handleSubmit = (e) => {
    e.preventDefault()
    if (page !== 1) setPage(1)
    else loadCatalog(1, filters)
  }

  const resetFilters = () => {
    const empty = { search: '', category: '', subcategory: '', brand: '', fuel_type: '', engine_type: '', min_hp: '', max_hp: '' }
    setFilters(empty)
    setPage(1)
    loadCatalog(1, empty)
  }

  return (
    <div className="mx-auto max-w-7xl px-4 py-10 sm:px-6 lg:px-8">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <span className="inline-flex items-center gap-1.5 rounded-full bg-[#102C24] px-3.5 py-1 text-[13px] font-semibold text-[#B7E36A]">
            <BookOpen className="h-3.5 w-3.5" />
            Master Indian Equipment Catalogue ({totalItems.toLocaleString('en-IN')} Items &amp; Variants)
          </span>
          <h1 className="mt-2.5 text-[34px] sm:text-[40px] font-extrabold">
            Indian Agricultural Equipment &amp; Tools Catalogue
          </h1>
          <p className="mt-1 text-[16px] text-[#737D75]">
            Search in English, हिंदी, or मराठी across tractors, water motors, sprinklers, drip kits, and small hand tools.
          </p>
        </div>

        <Link
          to="/equipment"
          className="btn-outline"
        >
          View Rental Listings &rarr;
        </Link>
      </div>

      <form onSubmit={handleSubmit} className="agri-card mt-6 grid gap-3.5 rounded-2xl p-5 sm:grid-cols-2 lg:grid-cols-6">
        <div className="relative lg:col-span-2">
          <Search className="absolute left-3.5 top-3.5 h-4 w-4 text-[#647067]" />
          <input
            type="text"
            placeholder="Search: tractor, पंप, खुरपी, तुषार सिंचन..."
            value={filters.search}
            onChange={(e) => setFilters((p) => ({ ...p, search: e.target.value }))}
            className="agri-input pl-10"
          />
        </div>

        <select
          value={filters.category}
          onChange={(e) => setFilters((p) => ({ ...p, category: e.target.value, subcategory: '' }))}
          className="agri-input"
        >
          <option value="">All Categories ({categories.length})</option>
          {categories.map((c) => (
            <option key={c.id} value={c.name}>
              {lang === 'hi' ? c.name_hi : lang === 'mr' ? c.name_mr : c.name} ({c.count})
            </option>
          ))}
        </select>

        <select
          value={filters.subcategory}
          onChange={(e) => setFilters((p) => ({ ...p, subcategory: e.target.value }))}
          className="agri-input"
        >
          <option value="">All Subcategories</option>
          {subcategories.map((s) => (
            <option key={s} value={s}>{s}</option>
          ))}
        </select>

        <select
          value={filters.fuel_type}
          onChange={(e) => setFilters((p) => ({ ...p, fuel_type: e.target.value }))}
          className="agri-input"
        >
          <option value="">All Fuel / Power Types</option>
          <option value="Petrol">Petrol</option>
          <option value="Diesel">Diesel</option>
          <option value="Electric">Electric</option>
          <option value="Battery">Battery</option>
          <option value="Manual">Manual</option>
          <option value="Solar">Solar</option>
          <option value="Tractor">Tractor PTO / Towed</option>
        </select>

        <div className="flex gap-2">
          <button
            type="submit"
            className="btn-primary flex-1 px-4"
          >
            {t('browse.applyFilters')}
          </button>
          <button
            type="button"
            onClick={resetFilters}
            className="btn-outline px-3"
          >
            {t('browse.reset')}
          </button>
        </div>
      </form>

      <div className="mt-4 text-[15px] font-medium text-[#647067]">
        Showing {items.length} of {total.toLocaleString('en-IN')} catalogue item(s)
      </div>

      {loading ? (
        <div className="mt-6 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
          {Array.from({ length: 6 }).map((_, idx) => (
            <EquipmentCardSkeleton key={idx} />
          ))}
        </div>
      ) : items.length === 0 ? (
        <FadeInSection className="mt-10 rounded-2xl border border-dashed border-[#D8D0C0] bg-white p-10 text-center text-[16px] text-slate-500">
          No catalogue items matched your search.
        </FadeInSection>
      ) : (
        <StaggerGrid className="mt-6 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
          {items.map((item) => {
            const displayName = getLocalizedField(item, 'name')
            const catName =
              lang === 'hi' ? item.category_hi : lang === 'mr' ? item.category_mr : item.category
            const hasPhoto = Boolean(item.image?.image_path)
            const altText =
              lang === 'hi'
                ? item.image?.alt_hi
                : lang === 'mr'
                  ? item.image?.alt_mr
                  : item.image?.alt_en

            return (
              <StaggerItem key={item.id}>
                <SpotlightCard
                  theme="light"
                  spotlightColor="#174B38"
                  intensity={0.11}
                  borderGlow={0.35}
                  spotlightSize={210}
                  flare={false}
                  className="group flex h-full flex-col !p-0 !rounded-2xl border border-[#DDE7D5] bg-white shadow-[0_4px_14px_-4px_rgba(16,44,36,0.06)] transition-all duration-200 hover:-translate-y-1 hover:border-[#174B38] hover:shadow-[0_14px_30px_-8px_rgba(16,44,36,0.14)]"
                >
                  <div className="relative aspect-[4/3] w-full overflow-hidden border-b border-[#DDE7D5] bg-[#DDE7D5]">
                    <GlareHover
                      width="100%"
                      height="100%"
                      borderRadius="0px"
                      borderColor="transparent"
                      glareColor="#B7E36A"
                      glareOpacity={0.18}
                      glareAngle={-35}
                      glareSize={26}
                      transitionDuration={500}
                      rimGlint={false}
                    >
                      {hasPhoto ? (
                        <img
                          src={item.image.image_path}
                          alt={altText || displayName}
                          loading="lazy"
                          className="h-full w-full object-cover transition-transform duration-500 ease-out group-hover:scale-105"
                        />
                      ) : (
                        <div className="flex h-full w-full flex-col items-center justify-center p-4 text-center text-[#102C24]">
                          <Wrench className="h-10 w-10 text-[#174B38]" />
                          <span className="mt-2 text-[14px] font-semibold">{item.subcategory}</span>
                          <span className="text-[12px] text-[#737D75]">Category Fallback</span>
                        </div>
                      )}
                    </GlareHover>
                    <span className="pointer-events-none absolute left-3 top-3 z-10 rounded-full bg-[#102C24]/90 px-3 py-1 text-[12px] font-semibold text-white">
                      {catName}
                    </span>
                  </div>

                  <div className="flex flex-1 flex-col p-5">
                    <h3 className="text-[19px] font-bold text-[#102C24] line-clamp-1">{displayName}</h3>
                    <p className="mt-1 text-[14px] text-[#737D75]">
                      {item.brand} • {item.model_variant}
                    </p>
                    <p className="mt-2 text-[14px] text-[#202923] line-clamp-2">
                      {item.power_rating ? `${item.power_rating} • ` : ''}
                      {item.capacity || item.size_spec}
                    </p>

                    <div className="mt-auto pt-4">
                      <Link
                        to={`/catalog/${item.id}`}
                        className="btn-outline w-full"
                      >
                        {t('card.viewDetails')}
                      </Link>
                    </div>
                  </div>
                </SpotlightCard>
              </StaggerItem>
            )
          })}
        </StaggerGrid>
      )}

      {totalPages > 1 && (
        <div className="mt-8 flex items-center justify-center gap-3">
          <button
            type="button"
            disabled={page <= 1}
            onClick={() => setPage((p) => p - 1)}
            className="rounded-lg border border-[#D8D0C0] bg-white px-4 py-2 text-[15px] disabled:opacity-40"
          >
            {t('browse.prev')}
          </button>
          <span className="text-[15px] text-slate-600">
            {t('browse.pageOf', { page, totalPages })}
          </span>
          <button
            type="button"
            disabled={page >= totalPages}
            onClick={() => setPage((p) => p + 1)}
            className="rounded-lg border border-[#D8D0C0] bg-white px-4 py-2 text-[15px] disabled:opacity-40"
          >
            {t('browse.next')}
          </button>
        </div>
      )}
    </div>
  )
}

