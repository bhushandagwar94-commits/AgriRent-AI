import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { motion } from 'framer-motion'
import {
  ArrowRight,
  CheckCircle2,
  MapPin,
  Search,
  Sparkles,
  Tractor,
  Sprout,
  Droplets,
  ShieldCheck,
  Wheat,
  PackageCheck,
  Database,
  UserCheck,
  Building2,
  Wrench,
  Trees,
  Milk,
  Truck,
  Hammer,
  Settings,
} from 'lucide-react'
import api from '../services/api'
import EquipmentCard from '../components/EquipmentCard'
import EquipmentSpotlight from '../components/EquipmentSpotlight'
import IndiaAvailabilityMap from '../components/IndiaAvailabilityMap'
import SpecularButton from '../components/SpecularButton'
import { usePageSeo } from '../hooks/usePageSeo'
import { AgriAuroraBackground, HeroGhostFibersBackground } from '../components/AgriBackground'
import BlurText from '../components/reactbits/BlurText'
import GradientText from '../components/reactbits/GradientText'
import CountUp from '../components/reactbits/CountUp'
import Magnet from '../components/reactbits/Magnet'
import SpotlightCard from '../components/reactbits/SpotlightCard'
import GlareHover from '../components/reactbits/GlareHover'
import AnimatedContent from '../components/reactbits/AnimatedContent'
import FadeContent from '../components/reactbits/FadeContent'
import {
  EASE_SMOOTH,
  EquipmentCardSkeleton,
  FadeInSection,
  StaggerGrid,
  StaggerItem,
} from '../components/MotionPrimitives'
import { EQUIPMENT_CATEGORIES_BY_GROUP, INDIA_STATES_AND_DISTRICTS } from '../data/indiaRegions'
import { useLanguage } from '../context/LanguageContext'

const CATEGORY_GROUPS = [
  { name: 'Tractors', icon: Tractor, image: '/images/equipment/tractor.jpg' },
  { name: 'Tractor Attachments', icon: Settings, image: '/images/catalog/disc-harrow.jpg' },
  { name: 'Irrigation', icon: Droplets, image: '/images/catalog/drip-irrigation.jpg' },
  { name: 'Spraying Equipment', icon: ShieldCheck, image: '/images/catalog/knapsack-sprayer.jpg' },
  { name: 'Land Preparation', icon: Wrench, image: '/images/equipment/rotavator.jpg' },
  { name: 'Sowing and Planting', icon: Sprout, image: '/images/equipment/seed-drill.jpg' },
  { name: 'Harvesting', icon: Wheat, image: '/images/equipment/harvester.jpg' },
  { name: 'Threshing and Processing', icon: PackageCheck, image: '/images/equipment/thresher.jpg' },
  { name: 'Horticulture', icon: Trees, image: '/images/catalog/pruning-shears.jpg' },
  { name: 'Dairy and Livestock', icon: Milk, image: '/images/catalog/milking-machine.jpg' },
  { name: 'Transport and Handling', icon: Truck, image: '/images/catalog/tractor-trailer.jpg' },
  { name: 'Small Tools and Gadgets', icon: Hammer, image: '/images/catalog/hand-sickle-hoe.jpg' },
]

export default function HomePage() {
  const { t } = useLanguage()
  const navigate = useNavigate()

  usePageSeo({
    title: 'AgriRent AI – Agricultural Equipment Rental & AI Recommendation Platform for Indian Farmers',
    description:
      'Discover, compare, and book tractors, rotavators, harvesters, water pumps, and farm machinery across India with AI-powered recommendations.',
    path: '/',
  })

  const [featured, setFeatured] = useState([])
  const [regions, setRegions] = useState({ states: [], districts: [], stats: null })
  const [catalogCounts, setCatalogCounts] = useState({})
  const [loading, setLoading] = useState(true)

  const [locState, setLocState] = useState('Maharashtra')
  const [locDistrict, setLocDistrict] = useState('')
  const [locCategoryGroup, setLocCategoryGroup] = useState('')

  useEffect(() => {
    Promise.all([
      api.get('/api/equipment', { params: { page: 1, page_size: 6 } }),
      api.get('/api/equipment/regions'),
      api.get('/api/catalog/categories'),
    ])
      .then(([eqRes, regRes, catRes]) => {
        setFeatured(eqRes.data.items || [])
        setRegions(regRes.data || { states: [], districts: [], stats: null })
        const map = {}
        for (const c of catRes.data?.categories || []) {
          map[c.name.toLowerCase()] = c.count || 0
        }
        setCatalogCounts(map)
      })
      .catch(() => { })
      .finally(() => setLoading(false))
  }, [])

  const handleSearch = (e) => {
    e.preventDefault()
    const params = new URLSearchParams()
    if (locState) params.set('state', locState)
    if (locDistrict) params.set('district', locDistrict)
    if (locCategoryGroup) params.set('category_group', locCategoryGroup)
    navigate(`/equipment?${params.toString()}`)
  }

  const districtOptions = INDIA_STATES_AND_DISTRICTS[locState] || []
  const stats = regions.stats

  return (
    <div className="bg-[#F5F3E9]">
      {/* Editorial Split Hero */}
      <section className="relative overflow-hidden bg-[#102C24] text-white">
        <HeroGhostFibersBackground />

        <div className="relative z-10 mx-auto grid max-w-7xl items-center gap-8 px-4 pb-16 pt-8 sm:gap-10 sm:px-6 sm:pb-20 sm:pt-12 lg:grid-cols-12 lg:gap-12 lg:px-8 lg:pb-24 lg:pt-16">
          <div className="lg:col-span-7 min-w-0">
            <motion.span
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.35, ease: EASE_SMOOTH }}
              className="inline-flex max-w-full items-center gap-2 rounded-full border border-[#B7E36A]/35 bg-[#174B38]/90 px-3.5 py-1.5 text-[12px] sm:px-4 sm:text-[14px] font-semibold tracking-wide"
            >
              <span className="h-2 w-2 shrink-0 rounded-full bg-[#B7E36A]" />
              <GradientText colors={['#B7E36A', '#FFFFFF', '#B7E36A']} animationSpeed={9}>
                {t('hero.badge')}
              </GradientText>
            </motion.span>

            <h1 className="mt-4 sm:mt-5 text-[clamp(1.75rem,6vw,3.375rem)] font-extrabold leading-[1.1] text-white">
              <BlurText
                key={t('hero.title')}
                text={t('hero.title')}
                animateBy="words"
                direction="bottom"
                delay={35}
                stepDuration={0.32}
                blur={6}
                distance={20}
                trigger="load"
              />
            </h1>

            <motion.p
              initial={{ opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.45, delay: 0.14, ease: EASE_SMOOTH }}
              className="mt-4 sm:mt-5 max-w-2xl text-[15.5px] text-[#DDE7D5] sm:text-[18px] lg:text-[19px] leading-relaxed"
            >
              {t('hero.subtitle')}
            </motion.p>

            <motion.div
              initial={{ opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.45, delay: 0.22, ease: EASE_SMOOTH }}
              className="mt-6 sm:mt-8 flex flex-col sm:flex-row sm:flex-wrap items-stretch sm:items-center gap-3 sm:gap-4"
            >
              <Magnet padding={28} magnetStrength={7}>
                <Link
                  to="/equipment"
                  className="inline-flex w-full sm:w-auto min-h-[48px] items-center justify-center gap-2 rounded-2xl border border-white/25 bg-white/10 px-5 sm:px-6 py-3 text-[15px] sm:text-[16px] font-semibold text-white backdrop-blur-xs transition hover:bg-white/20 active:scale-[0.98]"
                >
                  <Search className="h-4 w-4 text-[#B7E36A]" />
                  {t('hero.findBtn')}
                </Link>
              </Magnet>
              <SpecularButton
                size="md"
                radius={16}
                tint="#B7E36A"
                tintOpacity={0.95}
                textColor="#102C24"
                lineColor="#ecfccb"
                baseColor="#65a30d"
                intensity={1.0}
                idleIntensity={0.4}
                onClick={() => navigate('/equipment?available_only=true')}
                className="text-[16px] font-bold"
              >
                <Sparkles className="h-4 w-4" />
                {t('hero.aiBtn')}
                <ArrowRight className="h-4 w-4" />
              </SpecularButton>
            </motion.div>
          </div>

          <motion.div
            initial={{ opacity: 0, scale: 0.97 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ duration: 0.5, delay: 0.12, ease: EASE_SMOOTH }}
            className="relative lg:col-span-5"
          >
            <div className="relative overflow-hidden rounded-3xl border border-white/15 bg-[#174B38]/60 p-2 sm:p-2.5 shadow-2xl">
              <img
                src="/images/hero-india-farm.jpg"
                alt={t('hero.title')}
                className="h-56 w-full rounded-2xl object-cover sm:h-80 lg:h-96"
                onError={(e) => {
                  e.currentTarget.src = '/images/equipment/tractor.jpg'
                }}
              />
              <div className="pointer-events-none absolute inset-2 sm:inset-2.5 rounded-2xl bg-gradient-to-t from-[#102C24]/55 via-transparent to-transparent" />
            </div>
          </motion.div>
        </div>
      </section>

      {/* Floating Marketplace Search */}
      <section className="relative z-20 mx-auto -mt-8 sm:-mt-10 max-w-6xl px-4 sm:px-6 lg:px-8">
        <form onSubmit={handleSearch} className="agri-card rounded-2xl p-4 sm:p-6 shadow-xl">
          <div className="mb-4 flex items-center justify-between">
            <span className="text-[13px] font-bold uppercase tracking-wider text-[#174B38]">
              {t('home.searchTitle')}
            </span>
          </div>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4 lg:items-end">
            <div>
              <label className="agri-label">{t('home.stateLabel')}</label>
              <select
                value={locState}
                onChange={(e) => {
                  setLocState(e.target.value)
                  setLocDistrict('')
                }}
                className="agri-input"
              >
                <option value="">{t('home.allStates')}</option>
                {Object.keys(INDIA_STATES_AND_DISTRICTS).map((st) => (
                  <option key={st} value={st}>{st}</option>
                ))}
              </select>
            </div>

            <div>
              <label className="agri-label">{t('home.districtLabel')}</label>
              <select
                value={locDistrict}
                onChange={(e) => setLocDistrict(e.target.value)}
                className="agri-input"
              >
                <option value="">{t('home.allDistricts')}</option>
                {districtOptions.map((d) => (
                  <option key={d} value={d}>{d}</option>
                ))}
              </select>
            </div>

            <div>
              <label className="agri-label">{t('home.categoryLabel')}</label>
              <select
                value={locCategoryGroup}
                onChange={(e) => setLocCategoryGroup(e.target.value)}
                className="agri-input"
              >
                <option value="">{t('home.allCategories')}</option>
                {Object.keys(EQUIPMENT_CATEGORIES_BY_GROUP).map((g) => (
                  <option key={g} value={g}>
                    {t(`categoryGroups.${g}`, { defaultValue: g })}
                  </option>
                ))}
              </select>
            </div>

            <button type="submit" className="btn-lime w-full min-h-[44px] rounded-xl text-[16px]">
              <Search className="h-4 w-4" />
              {t('home.searchBtn')}
            </button>
          </div>
        </form>
      </section>

      {/* Featured Agricultural Equipment Marketplace */}
      <section className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8">
        <AnimatedContent distance={24} duration={0.55} threshold={0.15} once>
          <div className="flex flex-wrap items-end justify-between gap-4">
            <div>
              <h2 className="text-[clamp(1.5rem,4.5vw,2.25rem)] font-extrabold leading-tight">{t('home.featuredTitle')}</h2>
              <p className="mt-1.5 text-[15px] sm:text-[16px] text-[#737D75]">{t('home.featuredSub')}</p>
            </div>
            <Link
              to="/equipment"
              className="inline-flex items-center gap-1.5 rounded-xl border border-[#C8D6BE] bg-white px-4 py-2 text-[15px] font-semibold text-[#102C24] transition hover:bg-[#DDE7D5]"
            >
              {t('home.viewFullCatalog')} <ArrowRight className="h-4 w-4" />
            </Link>
          </div>
        </AnimatedContent>

        {loading ? (
          <div className="mt-8 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
            {[1, 2, 3].map((n) => (
              <EquipmentCardSkeleton key={n} />
            ))}
          </div>
        ) : featured.length === 0 ? (
          <div className="mt-8 rounded-2xl border border-dashed border-[#C8D6BE] bg-white p-10 text-center text-[16px] text-[#737D75]">
            {t('home.noEquipment')}
          </div>
        ) : (
          <StaggerGrid className="mt-8 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
            {featured.map((item) => (
              <StaggerItem key={item.id}>
                <EquipmentCard item={item} />
              </StaggerItem>
            ))}
          </StaggerGrid>
        )}
      </section>

      {/* Equipment Categories */}
      <section className="border-y border-[#DDE7D5] bg-[#F5F3E9] py-16">
        <FadeContent duration={0.6} threshold={0.1} className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <AnimatedContent distance={24} duration={0.55} threshold={0.15} once>
            <div className="flex flex-wrap items-end justify-between gap-4">
              <div>
                <h2 className="text-[clamp(1.5rem,4.5vw,2.25rem)] font-extrabold leading-tight text-[#102C24]">
                  {t('home.categoriesTitle')}
                </h2>
                <p className="mt-1.5 text-[15px] sm:text-[16px] text-[#737D75]">{t('home.categoriesSub')}</p>
              </div>
              <Link
                to="/equipment"
                className="inline-flex items-center gap-1.5 text-[15px] font-semibold text-[#174B38] transition-colors duration-200 hover:text-[#102C24] hover:underline"
              >
                {t('home.exploreAll')} <ArrowRight className="h-4 w-4" />
              </Link>
            </div>
          </AnimatedContent>

          <StaggerGrid className="mt-8 grid grid-cols-1 gap-4 sm:gap-5 min-[420px]:grid-cols-2 md:grid-cols-3 lg:grid-cols-4">
            {CATEGORY_GROUPS.map((cat) => {
              const Icon = cat.icon
              const subTypes = EQUIPMENT_CATEGORIES_BY_GROUP[cat.name] || []
              return (
                <StaggerItem key={cat.name}>
                  <SpotlightCard
                    theme="light"
                    spotlightColor="#174B38"
                    intensity={0.1}
                    borderGlow={0.35}
                    spotlightSize={200}
                    flare={false}
                    className="group h-full !p-0 !rounded-[16px] border border-[#DDE7D5] bg-white shadow-[0_4px_14px_-4px_rgba(16,44,36,0.06)] transition-all duration-200 ease-out hover:-translate-y-1 hover:border-[#174B38] hover:shadow-[0_12px_26px_-8px_rgba(16,44,36,0.14)]"
                  >
                    <Link
                      to={`/equipment?category_group=${encodeURIComponent(cat.name)}`}
                      className="flex h-full flex-col"
                    >
                      <div className="relative aspect-[16/10] w-full overflow-hidden border-b border-[#DDE7D5] bg-[#F5F3E9]">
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
                          <img
                            src={cat.image}
                            alt={t(`categoryGroups.${cat.name}`, { defaultValue: cat.name })}
                            loading="lazy"
                            className="h-full w-full object-cover transition-transform duration-300 ease-out group-hover:scale-105"
                          />
                        </GlareHover>
                        <span className="pointer-events-none absolute left-3 top-3 z-10 flex h-8 w-8 items-center justify-center rounded-lg border border-[#DDE7D5] bg-white/95 text-[#102C24] shadow-xs">
                          <Icon className="h-4 w-4 text-[#174B38]" />
                        </span>
                      </div>

                      <div className="flex flex-1 flex-col p-4 sm:p-5">
                        <div className="flex items-start justify-between gap-2">
                          <h3 className="text-[18px] sm:text-[19px] font-bold leading-snug text-[#102C24]">
                            {t(`categoryGroups.${cat.name}`, { defaultValue: cat.name })}
                          </h3>
                          <ArrowRight className="mt-1 h-4 w-4 shrink-0 text-[#737D75] transition-transform duration-200 group-hover:translate-x-0.5 group-hover:text-[#174B38]" />
                        </div>
                        <p className="mt-1.5 text-[14px] leading-relaxed text-[#737D75] line-clamp-2">
                          {subTypes.slice(0, 3).join(' • ')}
                        </p>
                        <div className="mt-auto pt-3 flex items-center justify-between border-t border-[#EFF5EE] text-xs">
                          <span className="font-semibold text-[#174B38]">
                            {catalogCounts[cat.name.toLowerCase()]
                              ? `${catalogCounts[cat.name.toLowerCase()]} reference models`
                              : 'Explore Category'}
                          </span>
                          <span className="font-bold text-[#102C24] group-hover:underline">
                            Explore &rarr;
                          </span>
                        </div>
                      </div>
                    </Link>
                  </SpotlightCard>
                </StaggerItem>
              )
            })}
          </StaggerGrid>
        </FadeContent>
      </section>

      <EquipmentSpotlight liveListings={featured} />

      {/* AI Recommendation Editorial Showcase */}
      <FadeInSection className="border-b border-[#DDE7D5] bg-white py-16">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <div className="grid gap-10 lg:grid-cols-12 lg:items-center">
            <div className="lg:col-span-7">
              <span className="inline-flex items-center gap-1.5 rounded-full bg-[#DDE7D5] px-3.5 py-1 text-[13px] font-bold text-[#102C24]">
                <Sparkles className="h-4 w-4 text-[#174B38]" />
                {t('home.aiSectionBadge')}
              </span>
              <h2 className="mt-3 text-[clamp(1.5rem,4.5vw,2.25rem)] font-extrabold leading-tight">{t('home.aiSectionTitle')}</h2>
              <p className="mt-3 text-[16px] sm:text-[17px] text-[#737D75] leading-relaxed">
                {t('home.aiSectionDesc')}
              </p>
              <div className="mt-6 grid gap-3 sm:grid-cols-2">
                {['cap1', 'cap2', 'cap3', 'cap4', 'cap5', 'cap6', 'cap7'].map((k) => (
                  <div key={k} className="flex items-start gap-2.5 text-[15px] text-[#202923]">
                    <CheckCircle2 className="mt-1 h-4 w-4 shrink-0 text-[#174B38]" />
                    <span>{t(`home.${k}`)}</span>
                  </div>
                ))}
              </div>
            </div>

            <div className="relative overflow-hidden lg:col-span-5 rounded-3xl bg-[#102C24] p-8 text-white shadow-xl border border-[#174B38]">
              <AgriAuroraBackground />
              <div className="relative z-10">
                <span className="inline-flex items-center gap-1.5 rounded-full bg-[#B7E36A]/15 px-3 py-1 text-xs font-semibold text-[#B7E36A]">
                  <Sparkles className="h-3.5 w-3.5" /> ML Engine
                </span>
                <h3 className="mt-4 text-2xl font-extrabold text-white">{t('hero.aiBtn')}</h3>
                <p className="mt-2.5 text-[16px] text-[#DDE7D5] leading-relaxed">
                  {t('recommend.subtitle')}
                </p>
                <div className="mt-7">
                  <Link to="/recommend" className="btn-lime w-full sm:w-auto text-[16px]">
                    <Sparkles className="h-4 w-4" />
                    {t('home.launchAI')}
                    <ArrowRight className="h-4 w-4" />
                  </Link>
                </div>
              </div>
            </div>
          </div>
        </div>
      </FadeInSection>

      {/* Interactive India Equipment Availability Map */}
      <section className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8">
        <div>
          <h2 className="text-[clamp(1.5rem,4.5vw,2.25rem)] font-extrabold leading-tight">{t('home.regionAvailability')}</h2>
          <p className="mt-1.5 text-[15px] sm:text-[16px] text-[#737D75]">{t('home.regionSub')}</p>
        </div>

        <IndiaAvailabilityMap
          onSelectStateFilter={(st) => navigate(`/equipment?state=${encodeURIComponent(st)}`)}
        />
      </section>

      {/* Real Platform Statistics */}
      {stats && (
        <section className="border-y border-[#DDE7D5] bg-[#DDE7D5]/45 py-14">
          <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
            <div className="flex items-center gap-2.5">
              <Database className="h-6 w-6 text-[#102C24]" />
              <h2 className="text-[28px] font-extrabold sm:text-[34px]">{t('home.statsTitle')}</h2>
            </div>
            <p className="mt-1.5 text-[16px] text-[#737D75]">{t('home.statsSub')}</p>

            <div className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
              {[
                [t('home.statTotalEquipment'), stats.total_equipment],
                [t('home.statAvailableNow'), stats.available_equipment],
                [t('home.statStates'), stats.states_covered],
                [t('home.statDistricts'), stats.districts_covered],
                [t('home.statBookings'), stats.total_bookings],
              ].map(([label, value]) => (
                <div key={label} className="agri-card rounded-2xl p-5">
                  <div className="text-[14px] font-medium text-[#737D75]">{label}</div>
                  <div className="mt-1.5 text-3xl font-extrabold text-[#102C24]">
                    <CountUp to={Number(value) || 0} duration={1.5} separator="," />
                  </div>
                </div>
              ))}
            </div>
          </div>
        </section>
      )}

      {/* Farmer & Owner Access */}
      <section className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8">
        <div className="mx-auto max-w-2xl text-center">
          <h2 className="text-[30px] font-extrabold sm:text-[34px]">{t('home.accessTitle')}</h2>
          <p className="mt-2 text-[16px] text-[#737D75]">{t('home.accessSub')}</p>
        </div>

        <div className="mt-8 grid gap-6 md:grid-cols-2">
          <div className="agri-card flex flex-col justify-between rounded-2xl p-7">
            <div>
              <div className="flex items-center gap-2.5 text-[20px] font-bold text-[#102C24]">
                <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#DDE7D5] text-[#102C24]">
                  <UserCheck className="h-5 w-5" />
                </span>
                {t('home.farmerAccessTitle')}
              </div>
              <p className="mt-3 text-[16px] text-[#737D75] leading-relaxed">
                {t('home.farmerAccessDesc')}
              </p>
            </div>
            <div className="mt-6 flex flex-wrap gap-3">
              <Link to="/register" className="btn-primary">
                {t('home.registerFarmerBtn')}
              </Link>
              <Link to="/login" className="btn-outline">
                {t('home.loginBtn')}
              </Link>
            </div>
          </div>

          <div className="agri-card flex flex-col justify-between rounded-2xl p-7">
            <div>
              <div className="flex items-center gap-2.5 text-[20px] font-bold text-[#102C24]">
                <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#102C24] text-[#B7E36A]">
                  <Building2 className="h-5 w-5" />
                </span>
                {t('home.ownerAccessTitle')}
              </div>
              <p className="mt-3 text-[16px] text-[#737D75] leading-relaxed">
                {t('home.ownerAccessDesc')}
              </p>
            </div>
            <div className="mt-6 flex flex-wrap gap-3">
              <Link to="/register" className="btn-primary">
                {t('home.registerOwnerBtn')}
              </Link>
              <Link to="/login" className="btn-outline">
                {t('home.loginBtn')}
              </Link>
            </div>
          </div>
        </div>
      </section>
    </div>
  )
}
