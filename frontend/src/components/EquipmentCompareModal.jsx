import { Link } from 'react-router-dom'
import { Scale, X, Trash2 } from 'lucide-react'
import { useLanguage } from '../context/LanguageContext'
import { formatINR } from '../utils/formatters'

export default function EquipmentCompareModal({ items = [], onClose, onRemove }) {
  const { getLocalizedField } = useLanguage()

  if (!items || items.length < 2) return null

  const lowestPriceItem = items.reduce((a, b) =>
    Number(a.rental_price_per_day) <= Number(b.rental_price_per_day) ? a : b
  )
  const highestCapItem = items.reduce((a, b) =>
    Number(a.max_land_capacity || 0) >= Number(b.max_land_capacity || 0) ? a : b
  )

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
      <div className="max-h-[88vh] w-full max-w-4xl overflow-auto rounded-2xl border border-[#DDE7D5] bg-white p-6 shadow-2xl">
        <div className="flex items-center justify-between border-b border-[#DDE7D5] pb-3">
          <h2 className="flex items-center gap-2 text-lg font-bold text-[#102C24]">
            <Scale className="h-5 w-5 text-[#174B38]" />
            Equipment Comparison ({items.length} listings)
          </h2>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close comparison"
            className="rounded-lg p-1.5 text-slate-500 hover:bg-slate-100"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {/* Comparison Intelligence Summary */}
        <div className="mt-4 rounded-xl border border-[#DDE7D5] bg-[#FAFAF6] p-3.5 text-xs text-[#202923] space-y-1">
          <div className="font-bold text-[#102C24]">Key Differences</div>
          <div>
            • <strong>Lower daily rental rate:</strong> {getLocalizedField(lowestPriceItem, 'name')} ({formatINR(lowestPriceItem.rental_price_per_day)} / {lowestPriceItem.pricing_unit})
          </div>
          <div>
            • <strong>Higher land capacity:</strong> {getLocalizedField(highestCapItem, 'name')} ({highestCapItem.max_land_capacity} {highestCapItem.capacity_unit})
          </div>
        </div>

        <div className="mt-4 overflow-x-auto">
          <table className="w-full min-w-[540px] text-left text-sm">
            <thead className="border-b border-[#DDE7D5] text-xs uppercase text-[#647067]">
              <tr>
                <th className="py-2 pr-4">Attribute</th>
                {items.map((c) => (
                  <th key={c.id} className="py-2 pr-4 font-bold text-[#102C24]">
                    <div className="flex items-center justify-between gap-2">
                      <span>{getLocalizedField(c, 'name')}</span>
                      {onRemove && (
                        <button
                          type="button"
                          onClick={() => onRemove(c.id)}
                          title="Remove from comparison"
                          className="rounded p-1 text-slate-400 hover:bg-red-50 hover:text-red-600"
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </button>
                      )}
                    </div>
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-[#EFF5EE] text-[13px]">
              <tr>
                <td className="py-2.5 pr-4 font-semibold text-[#647067]">Brand &amp; Model</td>
                {items.map((c) => (
                  <td key={c.id} className="py-2.5 pr-4">{c.brand_model || 'Not provided'}</td>
                ))}
              </tr>
              <tr>
                <td className="py-2.5 pr-4 font-semibold text-[#647067]">Category</td>
                {items.map((c) => (
                  <td key={c.id} className="py-2.5 pr-4">{c.category || 'Not provided'}</td>
                ))}
              </tr>
              <tr>
                <td className="py-2.5 pr-4 font-semibold text-[#647067]">Power (HP)</td>
                {items.map((c) => (
                  <td key={c.id} className="py-2.5 pr-4">
                    {c.horsepower ? `${c.horsepower} HP` : 'Not provided'}
                  </td>
                ))}
              </tr>
              <tr>
                <td className="py-2.5 pr-4 font-semibold text-[#647067]">Capacity</td>
                {items.map((c) => (
                  <td key={c.id} className="py-2.5 pr-4">
                    {c.max_land_capacity ? `${c.max_land_capacity} ${c.capacity_unit}` : 'Not provided'}
                  </td>
                ))}
              </tr>
              <tr>
                <td className="py-2.5 pr-4 font-semibold text-[#647067]">Suitable Crops</td>
                {items.map((c) => (
                  <td key={c.id} className="py-2.5 pr-4">
                    {(c.supported_crops || []).join(', ') || 'Not provided'}
                  </td>
                ))}
              </tr>
              <tr>
                <td className="py-2.5 pr-4 font-semibold text-[#647067]">Farming Activities</td>
                {items.map((c) => (
                  <td key={c.id} className="py-2.5 pr-4">
                    {(c.supported_activities || []).join(', ') || 'Not provided'}
                  </td>
                ))}
              </tr>
              <tr>
                <td className="py-2.5 pr-4 font-semibold text-[#647067]">Rental Price</td>
                {items.map((c) => (
                  <td key={c.id} className="py-2.5 pr-4 font-bold text-[#174B38]">
                    {formatINR(c.rental_price_per_day)} ({c.pricing_unit})
                  </td>
                ))}
              </tr>
              <tr>
                <td className="py-2.5 pr-4 font-semibold text-[#647067]">Owner &amp; Location</td>
                {items.map((c) => (
                  <td key={c.id} className="py-2.5 pr-4">
                    {c.owner_name || 'Owner'} ({[c.district, c.state].filter(Boolean).join(', ') || 'Not provided'})
                  </td>
                ))}
              </tr>
              <tr>
                <td className="py-2.5 pr-4 font-semibold text-[#647067]">Availability</td>
                {items.map((c) => (
                  <td key={c.id} className="py-2.5 pr-4">
                    {c.is_available ? 'Available' : 'Unavailable'}
                    {c.operator_available ? ' • Operator Available' : ''}
                  </td>
                ))}
              </tr>
              <tr>
                <td className="py-2.5 pr-4 font-semibold text-[#647067]">Actions</td>
                {items.map((c) => (
                  <td key={c.id} className="py-2.5 pr-4">
                    <div className="flex flex-wrap gap-2">
                      <Link
                        to={`/equipment/${c.id}`}
                        className="rounded-lg bg-[#102C24] px-2.5 py-1 text-xs font-semibold text-[#B7E36A] hover:bg-[#174B38]"
                      >
                        View &amp; Book
                      </Link>
                    </div>
                  </td>
                ))}
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}
