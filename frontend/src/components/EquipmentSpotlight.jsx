import { useState } from 'react'
import { Link } from 'react-router-dom'
import { ArrowRight, CheckCircle2, Sparkles } from 'lucide-react'
import { formatINR } from '../utils/formatters'

const SPOTLIGHT_ITEMS = [
  {
    key: 'Tractor',
    name: 'Agricultural Tractor (45–55 HP)',
    category: 'Tractors',
    image: '/images/equipment/tractor.jpg',
    description:
      'Versatile heavy-duty tractor suited for deep tillage, haulage, rotavator operation, and multi-crop land preparation.',
    specs: ['45–55 HP Diesel Engine', '8 Forward + 2 Reverse Gears', '540 RPM PTO • Hydraulics'],
    searchCategory: 'Tractors',
  },
  {
    key: 'Rotavator',
    name: 'Heavy-Duty 6ft Rotavator',
    category: 'Land Preparation',
    image: '/images/equipment/rotavator.jpg',
    description:
      'High-speed rotary tiller for fine seedbed preparation, residue mixing, and weed control in a single pass.',
    specs: ['6 ft Working Width', '35–55 HP Tractor Compatible', '42–48 L-Type Boron Blades'],
    searchCategory: 'Land Preparation',
  },
  {
    key: 'Harvester',
    name: 'Combine Harvester',
    category: 'Harvesting',
    image: '/images/equipment/harvester.jpg',
    description:
      'Self-propelled multi-crop combine harvester for fast, low-loss harvesting, threshing, and grain cleaning.',
    specs: ['Wheat, Paddy & Soybean', 'High-Capacity Grain Tank', 'Cuts 10–15 Acres/Day'],
    searchCategory: 'Harvesting',
  },
  {
    key: 'Power Tiller',
    name: 'Compact Power Tiller',
    category: 'Tractors',
    image: '/images/equipment/power-tiller.jpg',
    description:
      'Agile 8–12 HP walking tractor ideal for small plots, orchards, inter-cultivation, and wet puddling.',
    specs: ['8–12 HP Diesel / Petrol', 'Narrow Turning Radius', '1.5–3 Acres/Day Capacity'],
    searchCategory: 'Tractors',
  },
  {
    key: 'Seed Drill',
    name: 'Multi-Crop Seed Drill',
    category: 'Sowing and Planting',
    image: '/images/equipment/seed-drill.jpg',
    description:
      'Precision row-crop planter with fertilizer metering box for uniform seed depth and improved germination.',
    specs: ['9–11 Tyne Configuration', 'Adjustable Row Spacing', 'Soybean, Wheat & Gram'],
    searchCategory: 'Sowing and Planting',
  },
  {
    key: 'Water Pump',
    name: 'Agricultural Water Pump',
    category: 'Irrigation',
    image: '/images/catalog/water-pump.jpg',
    description:
      'Reliable high-discharge irrigation pump available across 1 HP to 10 HP ratings for wells, canals, and borewells.',
    specs: ['0.5 HP to 10 HP Variants', 'Electric / Diesel / Solar', '2" to 4" Suction & Delivery'],
    searchCategory: 'Irrigation',
  },
]

export default function EquipmentSpotlight({ liveListings = [] }) {
  const [activeIdx, setActiveIdx] = useState(0)
  const current = SPOTLIGHT_ITEMS[activeIdx]

  // Match real rental price only if an active listing exists
  const matchedListing = liveListings.find(
    (l) =>
      l.category?.toLowerCase().includes(current.key.toLowerCase()) ||
      l.name?.toLowerCase().includes(current.key.toLowerCase())
  )

  return (
    <section className="border-b border-[#DDE7D5] bg-white py-16">
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <span className="inline-flex items-center gap-1.5 rounded-full bg-[#DDE7D5] px-3 py-1 text-xs font-bold text-[#102C24]">
              <Sparkles className="h-3.5 w-3.5 text-[#174B38]" />
              Featured Machinery Spotlight
            </span>
            <h2 className="mt-2.5 text-[30px] font-extrabold text-[#102C24] sm:text-[36px]">
              Essential Equipment for Indian Farms
            </h2>
          </div>
          <div className="flex flex-wrap gap-1.5">
            {SPOTLIGHT_ITEMS.map((item, idx) => (
              <button
                key={item.key}
                type="button"
                onClick={() => setActiveIdx(idx)}
                className={`rounded-full px-3.5 py-1.5 text-xs font-semibold transition ${
                  idx === activeIdx
                    ? 'bg-[#102C24] text-[#B7E36A]'
                    : 'border border-[#DDE7D5] bg-[#FAFAF6] text-[#102C24] hover:border-[#174B38]'
                }`}
              >
                {item.key}
              </button>
            ))}
          </div>
        </div>

        <div className="mt-8 grid items-center gap-8 overflow-hidden rounded-3xl border border-[#DDE7D5] bg-[#FAFAF6] p-5 sm:p-8 lg:grid-cols-12">
          <div className="lg:col-span-6">
            <div className="aspect-[16/10] w-full overflow-hidden rounded-2xl border border-[#DDE7D5] bg-white">
              <img
                src={current.image}
                alt={current.name}
                loading="lazy"
                className="h-full w-full object-cover transition-transform duration-300 hover:scale-105"
              />
            </div>
          </div>

          <div className="lg:col-span-6 space-y-4">
            <div className="inline-block rounded-full border border-[#DDE7D5] bg-white px-3 py-1 text-xs font-semibold text-[#174B38]">
              {current.category}
            </div>
            <h3 className="text-2xl font-extrabold text-[#102C24] sm:text-3xl">
              {current.name}
            </h3>
            <p className="text-[15px] leading-relaxed text-[#647067]">
              {current.description}
            </p>
            <div className="space-y-2 pt-1">
              {current.specs.map((spec) => (
                <div key={spec} className="flex items-center gap-2 text-sm text-[#202923]">
                  <CheckCircle2 className="h-4 w-4 shrink-0 text-[#174B38]" />
                  <span>{spec}</span>
                </div>
              ))}
            </div>

            {matchedListing && (
              <div className="rounded-xl border border-[#DDE7D5] bg-white px-4 py-2.5 text-sm">
                <span className="text-[#647067]">Active rental listing from: </span>
                <span className="font-extrabold text-[#174B38]">
                  {formatINR(matchedListing.rental_price_per_day)} / {matchedListing.pricing_unit?.replace('per_', '') || 'day'}
                </span>
                <span className="ml-2 text-xs text-[#737D75]">({matchedListing.district}, {matchedListing.state})</span>
              </div>
            )}

            <div className="flex flex-wrap gap-3 pt-2">
              <Link
                to={`/equipment?category_group=${encodeURIComponent(current.searchCategory)}`}
                className="btn-lime px-6 text-sm"
              >
                Explore {current.key} Listings
                <ArrowRight className="h-4 w-4" />
              </Link>
              <Link
                to="/catalog"
                className="btn-outline px-5 text-sm"
              >
                View Reference Specs
              </Link>
            </div>
          </div>
        </div>
      </div>
    </section>
  )
}
