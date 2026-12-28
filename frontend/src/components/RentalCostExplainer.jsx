import { useEffect, useMemo, useState } from 'react'
import { Calculator, Info, Scale } from 'lucide-react'
import { formatINR } from '../utils/formatters'

/**
 * Documented Indian agricultural machinery ownership reference benchmarks
 * (approximate market/CHC reference ranges for educational comparison only —
 * NOT dealer quotations). Categories omitted here intentionally display the
 * unavailable notice rather than fabricating numbers.
 */
const OWNERSHIP_REFERENCE_BENCHMARKS = {
  Tractors: {
    purchasePrice: 680000,
    usefulLifeYears: 10,
    annualMaintenancePct: 0.05,
    dailyOperatingCost: 650,
    sourceNote: 'Indicative 40–50 HP tractor CHC reference benchmark (10-yr life, 5% annual upkeep).',
  },
  'Land Preparation': {
    purchasePrice: 115000,
    usefulLifeYears: 8,
    annualMaintenancePct: 0.05,
    dailyOperatingCost: 150,
    sourceNote: 'Indicative tractor-mounted implement reference benchmark (8-yr life, 5% annual upkeep).',
  },
  'Tractor Attachments': {
    purchasePrice: 95000,
    usefulLifeYears: 8,
    annualMaintenancePct: 0.04,
    dailyOperatingCost: 120,
    sourceNote: 'Indicative tractor attachment reference benchmark (8-yr life, 4% annual upkeep).',
  },
  'Sowing and Planting': {
    purchasePrice: 145000,
    usefulLifeYears: 8,
    annualMaintenancePct: 0.05,
    dailyOperatingCost: 140,
    sourceNote: 'Indicative seed drill / planter reference benchmark (8-yr life, 5% annual upkeep).',
  },
  'Spraying Equipment': {
    purchasePrice: 45000,
    usefulLifeYears: 5,
    annualMaintenancePct: 0.06,
    dailyOperatingCost: 120,
    sourceNote: 'Indicative power sprayer / HTP reference benchmark (5-yr life, 6% annual upkeep).',
  },
  Irrigation: {
    purchasePrice: 42000,
    usefulLifeYears: 7,
    annualMaintenancePct: 0.05,
    dailyOperatingCost: 140,
    sourceNote: 'Indicative agricultural pump / irrigation kit reference benchmark (7-yr life).',
  },
  Harvesting: {
    purchasePrice: 1450000,
    usefulLifeYears: 10,
    annualMaintenancePct: 0.06,
    dailyOperatingCost: 1400,
    sourceNote: 'Indicative harvester / reaper CHC reference benchmark (10-yr life, 6% annual upkeep).',
  },
  'Threshing and Processing': {
    purchasePrice: 165000,
    usefulLifeYears: 8,
    annualMaintenancePct: 0.05,
    dailyOperatingCost: 250,
    sourceNote: 'Indicative thresher / chaff cutter reference benchmark (8-yr life, 5% annual upkeep).',
  },
  Horticulture: {
    purchasePrice: 32000,
    usefulLifeYears: 5,
    annualMaintenancePct: 0.06,
    dailyOperatingCost: 110,
    sourceNote: 'Indicative brush cutter / orchard tool reference benchmark (5-yr life).',
  },
  'Dairy and Livestock': {
    purchasePrice: 55000,
    usefulLifeYears: 6,
    annualMaintenancePct: 0.05,
    dailyOperatingCost: 80,
    sourceNote: 'Indicative portable milking / dairy equipment reference benchmark (6-yr life).',
  },
  'Transport and Handling': {
    purchasePrice: 160000,
    usefulLifeYears: 10,
    annualMaintenancePct: 0.04,
    dailyOperatingCost: 100,
    sourceNote: 'Indicative agricultural trailer / tanker reference benchmark (10-yr life).',
  },
}

export default function RentalCostExplainer({ item, selectedDays = 0 }) {
  const dailyRate = Number(item?.rental_price_per_day || 0)
  const seasonalRate =
    item?.seasonal_rate && Number(item.seasonal_rate) > 0
      ? Number(item.seasonal_rate)
      : null

  const [plannedDays, setPlannedDays] = useState(selectedDays > 0 ? selectedDays : 5)
  const [planType, setPlanType] = useState('daily')
  const [deliveryCharge, setDeliveryCharge] = useState(0)

  useEffect(() => {
    if (selectedDays > 0) {
      setPlannedDays(selectedDays)
    }
  }, [selectedDays])

  const safeDays = Math.max(1, Math.min(365, Number(plannedDays) || 1))
  const safeDelivery = Math.max(0, Number(deliveryCharge) || 0)

  const rentalCharges =
    planType === 'seasonal' && seasonalRate != null
      ? seasonalRate
      : dailyRate * safeDays
  const totalRentalCost = Math.round((rentalCharges + safeDelivery) * 100) / 100

  const dailyPlanTotal = Math.round((dailyRate * safeDays + safeDelivery) * 100) / 100
  const seasonalPlanTotal =
    seasonalRate != null ? Math.round((seasonalRate + safeDelivery) * 100) / 100 : null

  const benchmark = useMemo(() => {
    if (!item?.category_group) return null
    return OWNERSHIP_REFERENCE_BENCHMARKS[item.category_group] || null
  }, [item?.category_group])

  const ownershipAnalysis = useMemo(() => {
    if (!benchmark || dailyRate <= 0) return null
    const annualDepreciation = benchmark.purchasePrice / benchmark.usefulLifeYears
    const annualMaintenance = benchmark.purchasePrice * benchmark.annualMaintenancePct
    const annualFixedCost = Math.round(annualDepreciation + annualMaintenance)
    const variableUsageCost = benchmark.dailyOperatingCost * safeDays
    const estimatedAnnualOwnershipCost = Math.round(annualFixedCost + variableUsageCost)

    const netDailyDiff = dailyRate - benchmark.dailyOperatingCost
    const breakEvenDays =
      netDailyDiff > 0 ? Math.ceil(annualFixedCost / netDailyDiff) : null

    const maxBar = Math.max(totalRentalCost, estimatedAnnualOwnershipCost, 1)

    return {
      annualDepreciation: Math.round(annualDepreciation),
      annualMaintenance: Math.round(annualMaintenance),
      annualFixedCost,
      variableUsageCost: Math.round(variableUsageCost),
      estimatedAnnualOwnershipCost,
      breakEvenDays,
      rentBarPct: Math.max(4, Math.round((totalRentalCost / maxBar) * 100)),
      ownBarPct: Math.max(4, Math.round((estimatedAnnualOwnershipCost / maxBar) * 100)),
    }
  }, [benchmark, dailyRate, safeDays, totalRentalCost])

  return (
    <section
      aria-label="Smart Rental Cost Calculator and Cost vs Own Explainer"
      className="agri-card rounded-2xl p-5 sm:p-6 space-y-5"
    >
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#DDE7D5] pb-3">
        <div className="flex items-center gap-2">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-[#102C24] text-[#B7E36A]">
            <Calculator className="h-4.5 w-4.5" />
          </div>
          <div>
            <h2 className="text-lg font-extrabold text-[#102C24]">
              Smart Rental Cost Calculator
            </h2>
            <p className="text-xs text-[#647067]">
              Uses listed owner rate ({formatINR(dailyRate)} / {item?.pricing_unit?.replace('per_', '') || 'day'})
            </p>
          </div>
        </div>

        {seasonalRate != null ? (
          <div className="inline-flex rounded-xl border border-[#DDE7D5] bg-[#F5F3E9] p-1 text-xs font-semibold">
            <button
              type="button"
              onClick={() => setPlanType('daily')}
              className={`rounded-lg px-3 py-1 transition ${
                planType === 'daily'
                  ? 'bg-[#102C24] text-[#B7E36A]'
                  : 'text-[#647067] hover:text-[#102C24]'
              }`}
            >
              Daily Rental
            </button>
            <button
              type="button"
              onClick={() => setPlanType('seasonal')}
              className={`rounded-lg px-3 py-1 transition ${
                planType === 'seasonal'
                  ? 'bg-[#102C24] text-[#B7E36A]'
                  : 'text-[#647067] hover:text-[#102C24]'
              }`}
            >
              Seasonal Rental
            </button>
          </div>
        ) : (
          <span className="rounded-full border border-[#DDE7D5] bg-[#FAFAF6] px-2.5 py-1 text-[11px] font-medium text-[#647067]">
            Daily Rate Only (Seasonal not configured)
          </span>
        )}
      </div>

      {/* Interactive Calculator Controls */}
      <div className="grid gap-4 sm:grid-cols-2">
        <div>
          <label htmlFor="calc-days" className="agri-label">
            Planned Usage Days ({safeDays} {safeDays === 1 ? 'day' : 'days'})
          </label>
          <input
            id="calc-days"
            type="number"
            min={1}
            max={365}
            value={plannedDays}
            onChange={(e) => setPlannedDays(e.target.value)}
            className="agri-input"
          />
          <input
            type="range"
            min={1}
            max={60}
            value={Math.min(60, safeDays)}
            onChange={(e) => setPlannedDays(e.target.value)}
            aria-label="Planned usage days slider"
            className="mt-2 w-full accent-[#174B38]"
          />
        </div>
        <div>
          <label htmlFor="calc-delivery" className="agri-label">
            Optional Delivery / Transport Charge (INR)
          </label>
          <input
            id="calc-delivery"
            type="number"
            min={0}
            step={50}
            value={deliveryCharge}
            onChange={(e) => setDeliveryCharge(e.target.value)}
            className="agri-input"
          />
          <p className="mt-1.5 text-[11px] text-[#737D75]">
            Enter agreed transport fee if applicable (0 for self-pickup).
          </p>
        </div>
      </div>

      {/* Estimated Rental Cost Summary */}
      <div className="rounded-xl border border-[#DDE7D5] bg-[#FAFAF6] p-4 text-sm space-y-1.5">
        <div className="flex justify-between text-[#202923]">
          <span>
            {planType === 'seasonal' && seasonalRate != null
              ? 'Seasonal Rental Rate'
              : `Rental Charges (${safeDays} × ${formatINR(dailyRate)})`}
          </span>
          <span className="font-semibold">{formatINR(rentalCharges)}</span>
        </div>
        <div className="flex justify-between text-[#202923]">
          <span>Additional / Transport Charges</span>
          <span className="font-semibold">{formatINR(safeDelivery)}</span>
        </div>
        <div className="flex justify-between border-t border-[#DDE7D5] pt-2 text-base font-extrabold text-[#102C24]">
          <span>Estimated Rental Cost</span>
          <span className="text-[#174B38]">{formatINR(totalRentalCost)}</span>
        </div>
        {seasonalPlanTotal != null && (
          <div className="pt-1 text-xs text-[#174B38]">
            Daily plan ({formatINR(dailyPlanTotal)}) vs. Seasonal plan ({formatINR(seasonalPlanTotal)}) — difference:{' '}
            <strong>{formatINR(Math.abs(dailyPlanTotal - seasonalPlanTotal))}</strong>
          </div>
        )}
      </div>

      {/* Cost vs. Own Mini-Explainer */}
      <div className="border-t border-[#DDE7D5] pt-4 space-y-4">
        <div className="flex items-center gap-2">
          <Scale className="h-4.5 w-4.5 text-[#174B38]" />
          <h3 className="text-base font-extrabold text-[#102C24]">
            Rent or Own? Understand Your Costs
          </h3>
        </div>

        {!ownershipAnalysis ? (
          <div className="flex items-start gap-2 rounded-xl border border-dashed border-[#D8D0C0] bg-[#FAFAF6] p-3.5 text-xs text-[#647067]">
            <Info className="h-4 w-4 shrink-0 text-[#174B38] mt-0.5" />
            <span>
              Ownership cost comparison is unavailable because verified reference prices are not configured.
            </span>
          </div>
        ) : (
          <div className="space-y-4">
            <div className="grid gap-3 sm:grid-cols-2">
              {/* Option A: Renting */}
              <div className="rounded-xl border border-[#174B38] bg-[#F5F3E9] p-3.5 space-y-1.5">
                <div className="text-xs font-extrabold uppercase tracking-wider text-[#174B38]">
                  Option A — Renting ({safeDays} days)
                </div>
                <div className="text-lg font-extrabold text-[#102C24]">
                  {formatINR(totalRentalCost)}
                </div>
                <div className="text-[11.5px] text-[#647067] space-y-0.5">
                  <div>Rental expense: {formatINR(rentalCharges)}</div>
                  <div>Transport / extras: {formatINR(safeDelivery)}</div>
                  <div>No capital lock-in or annual repair cost.</div>
                </div>
              </div>

              {/* Option B: Owning */}
              <div className="rounded-xl border border-[#DDE7D5] bg-white p-3.5 space-y-1.5">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-extrabold uppercase tracking-wider text-[#647067]">
                    Option B — Owning (1 Yr Ref.)
                  </span>
                  <span className="rounded-full bg-[#FAFAF6] px-2 py-0.5 text-[10px] font-semibold text-[#647067] border border-[#DDE7D5]">
                    Reference Estimate
                  </span>
                </div>
                <div className="text-lg font-extrabold text-[#102C24]">
                  {formatINR(ownershipAnalysis.estimatedAnnualOwnershipCost)}
                </div>
                <div className="text-[11.5px] text-[#647067] space-y-0.5">
                  <div>Ref. purchase price: {formatINR(benchmark.purchasePrice)}</div>
                  <div>
                    Annual depreciation + upkeep: {formatINR(ownershipAnalysis.annualFixedCost)}
                  </div>
                  <div>
                    Est. operating ({safeDays}d): {formatINR(ownershipAnalysis.variableUsageCost)}
                  </div>
                </div>
              </div>
            </div>

            {/* Compact Visual Bar Comparison */}
            <div className="rounded-xl border border-[#DDE7D5] bg-white p-3.5 space-y-2.5">
              <div className="space-y-1">
                <div className="flex justify-between text-xs font-semibold text-[#102C24]">
                  <span>Renting ({safeDays} days)</span>
                  <span>{formatINR(totalRentalCost)}</span>
                </div>
                <div className="h-3 w-full overflow-hidden rounded-full bg-[#EFF5EE]">
                  <div
                    className="h-full rounded-full bg-[#B7E36A] transition-all duration-300"
                    style={{ width: `${ownershipAnalysis.rentBarPct}%` }}
                  />
                </div>
              </div>
              <div className="space-y-1">
                <div className="flex justify-between text-xs font-semibold text-[#102C24]">
                  <span>Estimated Annual Ownership (Reference)</span>
                  <span>{formatINR(ownershipAnalysis.estimatedAnnualOwnershipCost)}</span>
                </div>
                <div className="h-3 w-full overflow-hidden rounded-full bg-[#EFF5EE]">
                  <div
                    className="h-full rounded-full bg-[#102C24] transition-all duration-300"
                    style={{ width: `${ownershipAnalysis.ownBarPct}%` }}
                  />
                </div>
              </div>
            </div>

            {/* Break-even Insight */}
            {ownershipAnalysis.breakEvenDays != null && (
              <div className="rounded-xl border border-[#B7E36A] bg-[#F5F3E9] px-3.5 py-2.5 text-xs text-[#102C24]">
                <p className="font-bold">
                  {safeDays < ownershipAnalysis.breakEvenDays
                    ? 'Based on the selected assumptions, renting is estimated to cost less for your planned usage.'
                    : `Based on the selected assumptions, ownership may become economical after approximately ${ownershipAnalysis.breakEvenDays} usage days per year.`}
                </p>
                <p className="mt-1 text-[11px] text-[#647067]">
                  Break-even threshold: ~{ownershipAnalysis.breakEvenDays} days/year = Fixed annual ownership ({formatINR(ownershipAnalysis.annualFixedCost)}) ÷ (Daily rental {formatINR(dailyRate)} − Est. daily operating {formatINR(benchmark.dailyOperatingCost)}).
                </p>
              </div>
            )}

            <p className="text-[11px] text-[#737D75]">
              <strong>Assumptions used:</strong> {benchmark.sourceNote} Figures are indicative reference estimates, not dealer quotations or financial advice.
            </p>
          </div>
        )}
      </div>
    </section>
  )
}
