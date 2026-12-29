import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { Wrench } from 'lucide-react'
import api from '../services/api'
import { useLanguage } from '../context/LanguageContext'
import { formatINR } from '../utils/formatters'
import { usePageSeo } from '../hooks/usePageSeo'

export default function CatalogDetailPage() {
  const { id } = useParams()
  const { lang, getLocalizedField } = useLanguage()
  const [item, setItem] = useState(null)
  const [loading, setLoading] = useState(true)

  usePageSeo({
    title: item
      ? `${item.standard_name || item.name} – Equipment Specifications | AgriRent AI`
      : 'Equipment Reference Specifications | AgriRent AI',
    description: item
      ? `Technical specifications and crop compatibility for ${item.standard_name || item.name} (${item.category || 'Agricultural Machinery'}) on AgriRent AI.`
      : 'View agricultural machinery reference specifications on AgriRent AI.',
    path: `/catalog/${id}`,
  })

  useEffect(() => {
    api
      .get(`/api/catalog/${id}`)
      .then(({ data }) => setItem(data))
      .catch(() => setItem(null))
      .finally(() => setLoading(false))
  }, [id])

  if (loading) {
    return <div className="mx-auto max-w-5xl px-4 py-12 text-[16px] text-slate-500">Loading product specifications...</div>
  }
  if (!item) {
    return (
      <div className="mx-auto max-w-5xl px-4 py-12 text-center">
        <p className="text-slate-600">Catalogue item not found.</p>
        <Link to="/catalog" className="mt-4 inline-block text-[15px] font-semibold text-[#15803D]">
          &larr; Back to Catalogue
        </Link>
      </div>
    )
  }

  const displayName = getLocalizedField(item, 'name')
  const catName = lang === 'hi' ? item.category_hi : lang === 'mr' ? item.category_mr : item.category

  return (
    <div className="mx-auto max-w-5xl px-4 py-10 sm:px-6 lg:px-8 space-y-6">
      <Link to="/catalog" className="text-[15px] font-semibold text-[#174B38] hover:underline">
        &larr; Back to Master Catalogue
      </Link>

      <div className="agri-card overflow-hidden rounded-2xl">
        <div className="aspect-[16/9] w-full bg-[#DDE7D5]">
          {item.image?.image_path ? (
            <img
              src={item.image.image_path}
              alt={displayName}
              className="h-full w-full object-cover"
            />
          ) : (
            <div className="flex h-full w-full flex-col items-center justify-center text-[#102C24]">
              <Wrench className="h-12 w-12 text-[#174B38]" />
              <span className="mt-2 font-semibold">{item.subcategory} (Category Fallback)</span>
            </div>
          )}
        </div>

        <div className="p-6 space-y-5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span className="rounded-full bg-[#102C24] px-3 py-1 text-[13px] font-semibold text-[#B7E36A]">
              {catName} • {item.subcategory}
            </span>
            <span className="text-[13px] text-[#737D75]">
              Reviewed: {item.last_reviewed_at}
            </span>
          </div>

          <h1 className="text-[32px] sm:text-[36px] font-extrabold">{displayName}</h1>
          <p className="text-[16px] text-[#202923]">{item.farming_purpose}</p>

          <div className="grid gap-4 rounded-xl border border-[#DDE7D5] bg-[#F5F3E9] p-5 sm:grid-cols-3">
            <div>
              <div className="text-[13px] text-[#737D75]">Brand &amp; Variant</div>
              <div className="text-[16px] font-bold text-[#102C24]">
                {item.brand} • {item.model_variant}
              </div>
            </div>
            <div>
              <div className="text-[13px] text-[#737D75]">Power Rating</div>
              <div className="text-[16px] font-bold text-[#102C24]">{item.power_rating || 'N/A'}</div>
            </div>
            <div>
              <div className="text-[13px] text-[#737D75]">Capacity / Size</div>
              <div className="text-[16px] font-bold text-[#102C24]">
                {item.capacity || item.size_spec || 'Standard'}
              </div>
            </div>
          </div>

          {item.specs && Object.keys(item.specs).length > 0 && (
            <div>
              <h2 className="text-[18px] font-bold">Technical Specifications</h2>
              <div className="mt-2 grid gap-2 sm:grid-cols-3">
                {Object.entries(item.specs).map(([k, v]) => (
                  <div key={k} className="rounded-lg border border-[#E3EAE3] bg-white px-3 py-2 text-[14px]">
                    <span className="capitalize text-[#647067]">{k.replaceAll('_', ' ')}: </span>
                    <span className="font-semibold text-[#14532D]">{String(v)}</span>
                  </div>
                ))}
              </div>
            </div>
          )}

          <div className="border-t border-[#E3EAE3] pt-4 text-[13px] text-[#647067] space-y-1">
            <div>Source Attribution: {item.source_attribution}</div>
            {item.image?.image_source && (
              <div>
                Image Attribution: {item.image.image_source} ({item.image.image_license})
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Matching Rental Listings */}
      <div className="luxury-card rounded-2xl p-6">
        <h2 className="text-[20px] font-bold">Matching Rental Listings</h2>
        {!item.matching_rentals || item.matching_rentals.length === 0 ? (
          <p className="mt-2 text-[15px] text-slate-600">
            No rental listings are currently linked to this exact variant. Check{' '}
            <Link to="/equipment" className="font-semibold text-[#15803D] underline">
              Browse Rental Equipment
            </Link>{' '}
            for nearby alternatives.
          </p>
        ) : (
          <div className="mt-4 grid gap-3 sm:grid-cols-2">
            {item.matching_rentals.map((r) => (
              <Link
                key={r.id}
                to={`/equipment/${r.id}`}
                className="flex items-center justify-between rounded-xl border border-[#E8E2D5] bg-[#FAF8F5] p-4 hover:border-[#143326]"
              >
                <div>
                  <div className="font-bold text-[#143326]">{r.name}</div>
                  <div className="text-[13px] text-slate-500">
                    {r.district}, {r.state}
                  </div>
                </div>
                <span className="text-[16px] font-bold text-[#15803D]">
                  {formatINR(r.rental_price_per_day)}
                </span>
              </Link>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}

