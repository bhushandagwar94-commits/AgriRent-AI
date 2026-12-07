import { Link } from 'react-router-dom'
import { MapPin, Star, CheckCircle2, XCircle, Bookmark, Building2, Wrench } from 'lucide-react'
import SpotlightCard from './reactbits/SpotlightCard'
import GlareHover from './reactbits/GlareHover'
import { formatINR } from '../utils/formatters'
import { useLanguage } from '../context/LanguageContext'

export default function EquipmentCard({
  item,
  matchScore = null,
  reasons = null,
  isSaved = false,
  onToggleSave = null,
}) {
  const { t, getLocalizedField } = useLanguage()
  const imageSrc = item.image_url || null
  const displayName = getLocalizedField(item, 'name')

  return (
    <SpotlightCard
      theme="light"
      spotlightColor="#174B38"
      intensity={0.12}
      borderGlow={0.35}
      spotlightSize={220}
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
          glareOpacity={0.2}
          glareAngle={-35}
          glareSize={28}
          transitionDuration={550}
          rimGlint={false}
        >
          {imageSrc ? (
            <img
              src={imageSrc}
              alt={`${displayName} – ${item.category} in ${item.district}, ${item.state}`}
              loading="lazy"
              className="h-full w-full object-cover transition-transform duration-500 ease-out group-hover:scale-105"
              onError={(e) => {
                e.currentTarget.style.display = 'none'
              }}
            />
          ) : (
            <div className="flex h-full w-full flex-col items-center justify-center p-4 text-center text-[#102C24]">
              <Wrench className="h-10 w-10 text-[#174B38]" />
              <span className="mt-2 text-[14px] font-semibold">{item.category}</span>
            </div>
          )}
        </GlareHover>
        <div className="pointer-events-none absolute inset-x-0 bottom-0 h-16 bg-gradient-to-t from-[#102C24]/50 to-transparent" />

        <span className="absolute left-3 top-3 rounded-full bg-[#102C24]/90 backdrop-blur-xs px-3 py-1 text-[12px] font-semibold text-white shadow-sm">
          {t(`categoryGroups.${item.category_group}`, { defaultValue: item.category })}
        </span>

        {matchScore !== null && (
          <span className="absolute right-3 top-3 rounded-full bg-[#B7E36A] px-3 py-1 text-[12px] font-extrabold text-[#102C24] shadow-sm">
            {matchScore}% {t('card.matchScore')}
          </span>
        )}

        {onToggleSave && (
          <button
            type="button"
            onClick={() => onToggleSave(item.id, isSaved)}
            title={isSaved ? t('card.unsaveTitle') : t('card.saveTitle')}
            className={`absolute bottom-3 right-3 rounded-full p-2 shadow-sm transition ${
              isSaved
                ? 'bg-[#B7E36A] text-[#102C24]'
                : 'bg-white/95 text-[#202923] hover:bg-white hover:text-[#102C24]'
            }`}
          >
            <Bookmark className={`h-4 w-4 ${isSaved ? 'fill-current' : ''}`} />
          </button>
        )}
      </div>

      <div className="flex flex-1 flex-col p-5">
        <div className="flex items-start justify-between gap-2">
          <h3 className="text-[19px] sm:text-[20px] font-bold leading-snug text-[#102C24] line-clamp-1">
            {displayName}
          </h3>
          {item.owner?.is_chc && (
            <span className="inline-flex shrink-0 items-center gap-1 rounded-md bg-[#DDE7D5] px-2 py-0.5 text-xs font-semibold text-[#102C24]">
              <Building2 className="h-3 w-3 text-[#174B38]" />
              {t('card.chcBadge')}
            </span>
          )}
        </div>

        <p className="mt-1.5 flex items-center gap-1.5 text-[14px] text-[#737D75]">
          <MapPin className="h-4 w-4 shrink-0 text-[#174B38]" />
          <span className="line-clamp-1">
            {item.village}
            {item.taluka && item.taluka !== item.village ? `, ${item.taluka}` : ''}, {item.district},{' '}
            {item.state}
          </span>
        </p>

        <div className="mt-3.5 flex items-baseline justify-between gap-2">
          <span className="text-[20px] font-extrabold text-[#102C24]">
            {formatINR(item.rental_price_per_day)}
            <span className="text-[13px] font-medium text-[#737D75]"> {t('card.perDay')}</span>
          </span>
          <span className="text-[13px] font-medium text-[#737D75] truncate">
            {item.max_land_capacity} {item.capacity_unit || 'acres/day'}
            {item.horsepower ? ` • ${item.horsepower} HP` : ''}
          </span>
        </div>

        <div className="mt-3 flex items-center justify-between text-[13px]">
          <span
            className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 font-semibold ${
              item.is_available
                ? 'bg-[#DDE7D5]/80 text-[#174B38]'
                : 'bg-red-50 text-red-700'
            }`}
          >
            {item.is_available ? (
              <CheckCircle2 className="h-3.5 w-3.5" />
            ) : (
              <XCircle className="h-3.5 w-3.5" />
            )}
            {item.is_available ? t('card.available') : t('card.notAvailable')}
          </span>
          {item.average_rating ? (
            <span className="inline-flex items-center gap-1 font-semibold text-[#202923]">
              <Star className="h-3.5 w-3.5 fill-[#B7E36A] text-[#174B38]" />
              {item.average_rating} ({item.review_count})
            </span>
          ) : (
            <span className="text-[#737D75]">{t('card.noReviews')}</span>
          )}
        </div>

        {reasons && reasons.length > 0 && (
          <ul className="mt-3.5 space-y-1 rounded-xl border border-[#DDE7D5] bg-[#F5F3E9] p-3 text-[13px] text-[#202923]">
            {reasons.slice(0, 4).map((reason, idx) => (
              <li key={idx}>• {reason}</li>
            ))}
          </ul>
        )}

        <div className="mt-auto flex gap-2.5 border-t border-[#F5F3E9] pt-4">
          <Link
            to={`/equipment/${item.id}`}
            className="btn-outline flex-1 px-3 text-[14px]"
          >
            {t('card.viewDetails')}
          </Link>
          <Link
            to={`/equipment/${item.id}?book=1`}
            className="btn-lime flex-1 min-h-[44px] rounded-xl px-3 text-[14px]"
          >
            {t('card.rentNow')}
          </Link>
        </div>
      </div>
    </SpotlightCard>
  )
}
