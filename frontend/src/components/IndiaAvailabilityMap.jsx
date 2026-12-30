import { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  MapPin,
  CheckCircle2,
  Info,
  ZoomIn,
  ZoomOut,
  RotateCcw,
  ArrowRight,
} from 'lucide-react'
import api from '../services/api'
import { useLanguage } from '../context/LanguageContext'
import { formatINR } from '../utils/formatters'

// Geographic bounding box for India (approx lon 68..97.6, lat 6.5..37.5)
const LON_MIN = 67.5
const LON_MAX = 98.0
const LAT_MIN = 6.2
const LAT_MAX = 37.6
const SVG_W = 760
const SVG_H = 840

function projectPoint([lon, lat]) {
  const x = ((lon - LON_MIN) / (LON_MAX - LON_MIN)) * SVG_W
  const y = ((LAT_MAX - lat) / (LAT_MAX - LAT_MIN)) * SVG_H
  return [x.toFixed(1), y.toFixed(1)]
}

function ringToPath(ring) {
  if (!ring || ring.length === 0) return ''
  return (
    ring
      .map((pt, idx) => {
        const [x, y] = projectPoint(pt)
        return `${idx === 0 ? 'M' : 'L'}${x},${y}`
      })
      .join(' ') + ' Z'
  )
}

function geometryToPath(geometry) {
  if (!geometry) return ''
  if (geometry.type === 'Polygon') {
    return geometry.coordinates.map(ringToPath).join(' ')
  }
  if (geometry.type === 'MultiPolygon') {
    return geometry.coordinates
      .map((poly) => poly.map(ringToPath).join(' '))
      .join(' ')
  }
  return ''
}

function getChoroplethColor(activeCount) {
  if (!activeCount || activeCount === 0) return '#E5E7EB' // Zero: Neutral Grey
  if (activeCount < 65) return '#DDE7D5' // Low density (1–64): Light Sage
  if (activeCount < 80) return '#174B38' // Moderate density (65–79): Emerald
  return '#102C24' // Higher / Very High density (80+): Forest Green
}

export default function IndiaAvailabilityMap({ onSelectStateFilter }) {
  const { getLocalizedField } = useLanguage()
  const [mapData, setMapData] = useState(null)
  const [geoFeatures, setGeoFeatures] = useState([])
  const [mapError, setMapError] = useState('')

  const [selectedState, setSelectedState] = useState('')
  const [selectedDistrict, setSelectedDistrict] = useState('')
  const [categoryFilter, setCategoryFilter] = useState('')
  const [hoveredState, setHoveredState] = useState(null)
  const [tooltipPos, setTooltipPos] = useState({ x: 0, y: 0 })

  // Zoom & Pan state
  const [zoom, setZoom] = useState(1)
  const [pan, setPan] = useState({ x: 0, y: 0 })
  const [dragging, setDragging] = useState(false)
  const [dragStart, setDragStart] = useState({ x: 0, y: 0 })

  const [listings, setListings] = useState([])
  const [loadingListings, setLoadingListings] = useState(false)

  useEffect(() => {
    Promise.all([
      api.get('/api/equipment/india-availability'),
      fetch('/geo/india_states.geojson').then((r) => {
        if (!r.ok) throw new Error('GeoJSON failed')
        return r.json()
      }),
    ])
      .then(([availRes, geo]) => {
        setMapData(availRes.data)
        const feats = (geo.features || []).map((f, idx) => ({
          id: `${f.properties?.state_name || 'state'}-${idx}`,
          name: f.properties?.state_name || 'Unknown',
          d: geometryToPath(f.geometry),
        }))
        setGeoFeatures(feats)
      })
      .catch(() => {
        setMapError('Could not load India geographical boundaries or availability data.')
      })
  }, [])

  useEffect(() => {
    setLoadingListings(true)
    const params = { page: 1, page_size: 12 }
    if (selectedState) params.state = selectedState
    if (selectedDistrict) params.district = selectedDistrict
    if (categoryFilter) params.category_group = categoryFilter

    api
      .get('/api/equipment', { params })
      .then(({ data }) => setListings(data.items || []))
      .catch(() => setListings([]))
      .finally(() => setLoadingListings(false))
  }, [selectedState, selectedDistrict, categoryFilter])

  const stateStatsByName = useMemo(() => {
    const map = {}
    for (const st of mapData?.states || []) {
      map[st.state.toLowerCase()] = st
    }
    return map
  }, [mapData])

  const selectedStateInfo = selectedState
    ? stateStatsByName[selectedState.toLowerCase()] || {
        state: selectedState,
        active_count: 0,
        available_count: 0,
        categories: [],
        districts: {},
      }
    : null

  const availableDistricts = selectedStateInfo
    ? Object.keys(selectedStateInfo.districts || {}).sort()
    : []

  const handleResetView = () => {
    setZoom(1)
    setPan({ x: 0, y: 0 })
    setSelectedState('')
    setSelectedDistrict('')
    setCategoryFilter('')
  }

  const handleMouseMove = (e) => {
    const rect = e.currentTarget.getBoundingClientRect()
    setTooltipPos({ x: e.clientX - rect.left, y: e.clientY - rect.top })
    if (dragging) {
      setPan((prev) => ({
        x: prev.x + (e.clientX - dragStart.x),
        y: prev.y + (e.clientY - dragStart.y),
      }))
      setDragStart({ x: e.clientX, y: e.clientY })
    }
  }

  if (mapError) {
    return (
      <div className="agri-card mt-8 rounded-2xl border-red-200 bg-red-50 p-6 text-sm text-red-700">
        {mapError}
      </div>
    )
  }

  if (!mapData || geoFeatures.length === 0) {
    return (
      <div className="agri-card mt-8 rounded-2xl p-6 text-sm text-[#647067]">
        Loading interactive India geographical map...
      </div>
    )
  }

  return (
    <div className="mt-8 grid gap-6 lg:grid-cols-12">
      {/* Left (~70% / 8 cols): Real Interactive Geographical Map of India */}
      <div className="agri-card relative flex flex-col overflow-hidden rounded-2xl p-4 sm:p-5 lg:col-span-8">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <div className="flex flex-wrap items-center gap-3 text-xs">
            <span className="font-bold text-[#102C24]">
              Active Rental Listings: {mapData.total_active_rentals}
            </span>
            <span className="text-[#737D75]">•</span>
            <span className="font-semibold text-[#174B38]">
              Available Now: {mapData.total_available_rentals}
            </span>
          </div>

          {/* Zoom & Reset Controls */}
          <div className="flex items-center gap-1.5">
            <button
              type="button"
              onClick={() => setZoom((z) => Math.min(3, +(z + 0.35).toFixed(2)))}
              aria-label="Zoom in"
              title="Zoom in"
              className="rounded-lg border border-[#DDE7D5] bg-white p-1.5 text-[#102C24] hover:bg-[#DDE7D5]"
            >
              <ZoomIn className="h-4 w-4" />
            </button>
            <button
              type="button"
              onClick={() => setZoom((z) => Math.max(1, +(z - 0.35).toFixed(2)))}
              aria-label="Zoom out"
              title="Zoom out"
              className="rounded-lg border border-[#DDE7D5] bg-white p-1.5 text-[#102C24] hover:bg-[#DDE7D5]"
            >
              <ZoomOut className="h-4 w-4" />
            </button>
            <button
              type="button"
              onClick={handleResetView}
              className="inline-flex items-center gap-1 rounded-lg border border-[#DDE7D5] bg-white px-2.5 py-1.5 text-xs font-semibold text-[#102C24] hover:bg-[#DDE7D5]"
            >
              <RotateCcw className="h-3.5 w-3.5" /> Reset India View
            </button>
          </div>
        </div>

        {/* SVG Choropleth Map Container */}
        <div
          className="relative flex-1 min-h-[280px] sm:min-h-[480px] lg:min-h-[540px] w-full overflow-hidden rounded-xl border border-[#DDE7D5] bg-[#F5F3E9] select-none touch-pan-y"
          onMouseMove={handleMouseMove}
          onMouseDown={(e) => {
            if (zoom > 1) {
              setDragging(true)
              setDragStart({ x: e.clientX, y: e.clientY })
            }
          }}
          onMouseUp={() => setDragging(false)}
          onMouseLeave={() => {
            setDragging(false)
            setHoveredState(null)
          }}
          onTouchStart={(e) => {
            if (zoom > 1 && e.touches.length === 1) {
              setDragging(true)
              setDragStart({ x: e.touches[0].clientX, y: e.touches[0].clientY })
            }
          }}
          onTouchMove={(e) => {
            if (dragging && zoom > 1 && e.touches.length === 1) {
              const t = e.touches[0]
              setPan((prev) => ({
                x: prev.x + (t.clientX - dragStart.x),
                y: prev.y + (t.clientY - dragStart.y),
              }))
              setDragStart({ x: t.clientX, y: t.clientY })
            }
          }}
          onTouchEnd={() => setDragging(false)}
        >
          <svg
            viewBox={`0 0 ${SVG_W} ${SVG_H}`}
            role="img"
            aria-label="Interactive geographical map of India showing active agricultural equipment rentals by state"
            className={`h-full w-full max-h-[560px] mx-auto transition-transform duration-150 ${
              zoom > 1 ? 'cursor-grab active:cursor-grabbing' : 'cursor-pointer'
            }`}
            style={{
              transform: `translate(${pan.x}px, ${pan.y}px) scale(${zoom})`,
              transformOrigin: 'center center',
            }}
          >
            {geoFeatures.map((feat) => {
              const info = stateStatsByName[feat.name.toLowerCase()]
              const count = info?.active_count || 0
              const isVeryHigh = count >= 90
              const isSelected =
                selectedState && feat.name.toLowerCase() === selectedState.toLowerCase()
              const isHovered =
                hoveredState && hoveredState.name.toLowerCase() === feat.name.toLowerCase()

              const selectThisState = () => {
                setSelectedState(feat.name)
                setSelectedDistrict('')
                setCategoryFilter('')
              }

              return (
                <path
                  key={feat.id}
                  d={feat.d}
                  tabIndex={0}
                  role="button"
                  aria-label={`${feat.name}: ${count} active rental listings`}
                  fill={getChoroplethColor(count)}
                  stroke={
                    isSelected
                      ? '#B7E36A'
                      : isHovered
                        ? '#102C24'
                        : isVeryHigh
                          ? '#B7E36A'
                          : '#FFFFFF'
                  }
                  strokeWidth={isSelected ? 2.6 : isHovered ? 1.8 : isVeryHigh ? 1.35 : 0.9}
                  fillOpacity={isSelected ? 1 : isHovered ? 0.95 : 0.92}
                  className="transition-colors duration-150 focus:outline-none"
                  onMouseEnter={() =>
                    setHoveredState({
                      name: feat.name,
                      count,
                      categoriesCount: info?.categories?.length || 0,
                    })
                  }
                  onKeyDown={(e) => {
                    if (e.key === 'Enter' || e.key === ' ') {
                      e.preventDefault()
                      selectThisState()
                    }
                  }}
                  onClick={(e) => {
                    e.stopPropagation()
                    selectThisState()
                  }}
                />
              )
            })}
          </svg>

          {/* Hover Tooltip */}
          {hoveredState && (
            <div
              className="pointer-events-none absolute z-20 max-w-[180px] rounded-xl border border-[#B7E36A]/50 bg-[#102C24]/95 px-3 py-2 text-xs text-white shadow-lg"
              style={{
                left: Math.max(8, Math.min(tooltipPos.x + 12, 110)),
                top: Math.max(tooltipPos.y - 54, 10),
              }}
            >
              <div className="font-bold text-[#B7E36A]">{hoveredState.name}</div>
              <div>Active Rentals: <strong>{hoveredState.count}</strong></div>
              {hoveredState.categoriesCount > 0 && (
                <div className="text-[#DDE7D5]">Categories: {hoveredState.categoriesCount}</div>
              )}
            </div>
          )}
        </div>

        {/* Choropleth Legend */}
        <div className="mt-3 flex flex-wrap items-center justify-between gap-2 text-xs text-[#647067]">
          <span>Click any state or Union Territory to filter rental listings.</span>
          <div className="flex flex-wrap items-center gap-3">
            <span className="inline-flex items-center gap-1.5">
              <span className="h-3 w-3 rounded-xs border border-slate-300 bg-[#E5E7EB]" /> 0 listings
            </span>
            <span className="inline-flex items-center gap-1.5">
              <span className="h-3 w-3 rounded-xs border border-[#9FB596] bg-[#DDE7D5]" /> 1–64 (Low)
            </span>
            <span className="inline-flex items-center gap-1.5">
              <span className="h-3 w-3 rounded-xs bg-[#174B38]" /> 65–79 (Moderate)
            </span>
            <span className="inline-flex items-center gap-1.5">
              <span className="h-3 w-3 rounded-xs bg-[#102C24]" /> 80–89 (High)
            </span>
            <span className="inline-flex items-center gap-1.5">
              <span className="h-3 w-3 rounded-xs border-2 border-[#B7E36A] bg-[#102C24]" /> 90+ (Very High)
            </span>
          </div>
        </div>
      </div>

      {/* Right (~30% / 4 cols): Selected State Details & Equipment Listings Panel */}
      <div className="agri-card flex flex-col rounded-2xl p-4 sm:p-5 lg:col-span-4">
        <div className="border-b border-[#DDE7D5] pb-3">
          <div className="flex items-center justify-between gap-2">
            <h3 className="flex items-center gap-1.5 text-lg font-extrabold text-[#102C24]">
              <MapPin className="h-4.5 w-4.5 text-[#174B38]" />
              {selectedState ? selectedState : 'All India Rentals'}
            </h3>
            {selectedState && (
              <button
                type="button"
                onClick={handleResetView}
                className="text-xs font-semibold text-[#174B38] hover:underline"
              >
                All India
              </button>
            )}
          </div>
          <p className="mt-1 text-xs text-[#647067]">
            {selectedStateInfo
              ? `${selectedStateInfo.active_count} active rental listing(s) • ${selectedStateInfo.available_count} available now`
              : `${mapData.total_active_rentals} active rental listings across India`}
          </p>

          {/* District & Category Filters for Selected State */}
          {selectedState && (
            <div className="mt-3 space-y-2">
              {availableDistricts.length > 0 && (
                <select
                  value={selectedDistrict}
                  onChange={(e) => setSelectedDistrict(e.target.value)}
                  className="agri-input py-1.5 text-xs"
                >
                  <option value="">All Districts in {selectedState}</option>
                  {availableDistricts.map((d) => (
                    <option key={d} value={d}>
                      {d} ({selectedStateInfo?.districts?.[d] || 0})
                    </option>
                  ))}
                </select>
              )}
              {selectedStateInfo?.categories?.length > 0 && (
                <div className="flex flex-wrap gap-1.5">
                  {selectedStateInfo.categories.map((cat) => (
                    <button
                      key={cat}
                      type="button"
                      onClick={() => setCategoryFilter(cat === categoryFilter ? '' : cat)}
                      className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold transition ${
                        cat === categoryFilter
                          ? 'bg-[#102C24] text-[#B7E36A]'
                          : 'border border-[#DDE7D5] bg-[#FAFAF6] text-[#174B38]'
                      }`}
                    >
                      {cat}
                    </button>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>

        {/* Listings inside Details Panel */}
        <div className="mt-3 flex-1 max-h-[430px] overflow-y-auto space-y-2.5 pr-1">
          {loadingListings ? (
            <div className="space-y-2.5">
              {[1, 2, 3].map((n) => (
                <div key={n} className="h-20 animate-pulse rounded-xl bg-[#EEF2EB]" />
              ))}
            </div>
          ) : listings.length === 0 ? (
            <div className="rounded-xl border border-dashed border-[#D8D0C0] bg-[#FAFAF6] p-4 space-y-3">
              <div className="flex items-start gap-2 text-xs text-[#102C24]">
                <Info className="h-4 w-4 shrink-0 text-[#174B38] mt-0.5" />
                <div>
                  <p className="font-bold">
                    No live rentals in {selectedDistrict || selectedState || 'this region'} yet.
                  </p>
                  <p className="mt-1 text-[11px] text-[#647067]">
                    Active owner listings are shown separately from reference equipment models. You can explore the reference catalogue or list your own machinery to expand local availability.
                  </p>
                </div>
              </div>
              <div className="flex flex-col gap-2">
                <Link
                  to={
                    categoryFilter
                      ? `/catalog?category=${encodeURIComponent(categoryFilter)}`
                      : '/catalog'
                  }
                  className="inline-flex items-center justify-center gap-1.5 rounded-xl border border-[#174B38] bg-white px-3 py-2 text-xs font-bold text-[#102C24] transition hover:bg-[#DDE7D5]"
                >
                  Browse {Number(mapData?.catalog_reference_count || 0).toLocaleString('en-IN')} Equipment Models
                  <ArrowRight className="h-3.5 w-3.5" />
                </Link>
                <p className="text-[10.5px] text-[#737D75]">
                  Catalogue models are reference specifications and are not automatically bookable for rent.
                </p>
                <Link
                  to="/register?role=owner"
                  className="inline-flex items-center justify-center gap-1.5 rounded-xl bg-[#102C24] px-3 py-2 text-xs font-bold text-[#B7E36A] transition hover:bg-[#174B38]"
                >
                  List Your Equipment
                  <ArrowRight className="h-3.5 w-3.5" />
                </Link>
              </div>
            </div>
          ) : (
            listings.map((eq) => (
              <div
                key={eq.id}
                className="flex items-start gap-2.5 rounded-xl border border-[#DDE7D5] bg-[#FAFAF6] p-2.5 transition hover:border-[#174B38] hover:bg-white"
              >
                <img
                  src={eq.image_url || '/images/equipment/tractor.jpg'}
                  alt={getLocalizedField(eq, 'name')}
                  loading="lazy"
                  className="h-14 w-14 shrink-0 rounded-lg border border-[#DDE7D5] object-cover"
                />
                <div className="min-w-0 flex-1">
                  <div className="truncate text-xs font-bold text-[#102C24]">
                    {getLocalizedField(eq, 'name')}
                  </div>
                  <div className="truncate text-[11px] text-[#737D75]">
                    {eq.district}, {eq.state}
                  </div>
                  <div className="mt-1 flex items-center justify-between text-xs">
                    <span className="font-extrabold text-[#174B38]">
                      {formatINR(eq.rental_price_per_day)}
                    </span>
                    <div className="flex items-center gap-1.5">
                      {eq.is_available && (
                        <CheckCircle2 className="h-3.5 w-3.5 text-[#174B38]" title="Available" />
                      )}
                      <Link
                        to={`/equipment/${eq.id}`}
                        className="rounded-lg bg-[#102C24] px-2 py-0.5 text-[10.5px] font-semibold text-[#B7E36A] hover:bg-[#174B38]"
                      >
                        View Details
                      </Link>
                    </div>
                  </div>
                </div>
              </div>
            ))
          )}
        </div>

        <div className="mt-4 border-t border-[#DDE7D5] pt-3">
          <Link
            to={
              selectedState
                ? `/equipment?state=${encodeURIComponent(selectedState)}`
                : '/equipment'
            }
            onClick={() => {
              if (selectedState && onSelectStateFilter) {
                onSelectStateFilter(selectedState)
              }
            }}
            className="btn-lime w-full text-xs"
          >
            View All Listings {selectedState ? `in ${selectedState}` : ''}
            <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        </div>
      </div>
    </div>
  )
}
