import { useEffect, useState } from 'react'
import { ChevronLeft, ChevronRight, Calendar as CalendarIcon } from 'lucide-react'
import api from '../services/api'

function toISO(y, m, d) {
  return `${y}-${String(m + 1).padStart(2, '0')}-${String(d).padStart(2, '0')}`
}

function inRanges(iso, ranges) {
  return (ranges || []).some((r) => iso >= r.start_date && iso <= r.end_date)
}

export default function BookingCalendar({ equipmentId, startDate, endDate, onSelectRange }) {
  const today = new Date()
  const todayISO = toISO(today.getFullYear(), today.getMonth(), today.getDate())

  const [viewYear, setViewYear] = useState(today.getFullYear())
  const [viewMonth, setViewMonth] = useState(today.getMonth())
  const [availability, setAvailability] = useState({
    is_available: true,
    booked_ranges: [],
    pending_ranges: [],
    blocked_ranges: [],
  })

  useEffect(() => {
    if (!equipmentId) return
    api
      .get(`/api/equipment/${equipmentId}/availability`)
      .then(({ data }) => {
        if (data) setAvailability(data)
      })
      .catch(() => {})
  }, [equipmentId])

  const firstDay = new Date(viewYear, viewMonth, 1).getDay()
  const daysInMonth = new Date(viewYear, viewMonth + 1, 0).getDate()
  const monthLabel = new Date(viewYear, viewMonth, 1).toLocaleString('en-IN', {
    month: 'long',
    year: 'numeric',
  })

  const prevMonth = () => {
    if (viewMonth === 0) {
      setViewMonth(11)
      setViewYear((y) => y - 1)
    } else {
      setViewMonth((m) => m - 1)
    }
  }

  const nextMonth = () => {
    if (viewMonth === 11) {
      setViewMonth(0)
      setViewYear((y) => y + 1)
    } else {
      setViewMonth((m) => m + 1)
    }
  }

  const handleDayClick = (iso, isDisabled) => {
    if (isDisabled || !onSelectRange) return
    if (!startDate || (startDate && endDate)) {
      onSelectRange(iso, '')
    } else if (iso < startDate) {
      onSelectRange(iso, '')
    } else {
      onSelectRange(startDate, iso)
    }
  }

  const cells = []
  for (let i = 0; i < firstDay; i++) cells.push(null)
  for (let d = 1; d <= daysInMonth; d++) cells.push(d)

  return (
    <div className="rounded-xl border border-[#DDE7D5] bg-[#FAFAF6] p-3.5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="flex items-center gap-1.5 text-xs font-bold text-[#102C24]">
          <CalendarIcon className="h-3.5 w-3.5 text-[#174B38]" />
          Availability Calendar
        </span>
        <div className="flex items-center gap-1">
          <button
            type="button"
            onClick={prevMonth}
            aria-label="Previous month"
            className="rounded-lg p-1 text-[#102C24] hover:bg-[#DDE7D5]"
          >
            <ChevronLeft className="h-4 w-4" />
          </button>
          <span className="min-w-[105px] text-center text-xs font-semibold text-[#102C24]">
            {monthLabel}
          </span>
          <button
            type="button"
            onClick={nextMonth}
            aria-label="Next month"
            className="rounded-lg p-1 text-[#102C24] hover:bg-[#DDE7D5]"
          >
            <ChevronRight className="h-4 w-4" />
          </button>
        </div>
      </div>

      <div className="mt-2.5 grid grid-cols-7 gap-1 text-center text-[10px] font-semibold text-[#737D75]">
        {['Su', 'Mo', 'Tu', 'We', 'Th', 'Fr', 'Sa'].map((d) => (
          <div key={d}>{d}</div>
        ))}
      </div>

      <div className="mt-1 grid grid-cols-7 gap-1 text-center text-[11px]">
        {cells.map((day, idx) => {
          if (!day) return <div key={`e-${idx}`} />
          const iso = toISO(viewYear, viewMonth, day)
          const isPast = iso < todayISO
          const isBooked = inRanges(iso, availability.booked_ranges)
          const isBlocked = inRanges(iso, availability.blocked_ranges) || !availability.is_available
          const isPending = inRanges(iso, availability.pending_ranges)
          const isSelected = Boolean(
            (startDate && iso === startDate) ||
              (endDate && iso === endDate) ||
              (startDate && endDate && iso > startDate && iso < endDate)
          )
          const isDisabled = isPast || isBooked || isBlocked

          let cls = 'bg-white text-[#102C24] border-[#DDE7D5] hover:border-[#174B38]'
          if (isSelected) {
            cls = 'bg-[#174B38] text-[#B7E36A] border-[#102C24] font-bold'
          } else if (isBooked || isBlocked) {
            cls = 'bg-red-100 text-red-700 border-red-200 cursor-not-allowed line-through'
          } else if (isPending) {
            cls = 'bg-amber-100 text-amber-800 border-amber-200'
          } else if (isPast) {
            cls = 'bg-slate-100 text-slate-400 border-slate-200 cursor-not-allowed'
          }

          return (
            <button
              key={iso}
              type="button"
              disabled={isDisabled}
              onClick={() => handleDayClick(iso, isDisabled)}
              className={`rounded-lg border py-1 transition ${cls}`}
            >
              {day}
            </button>
          )
        })}
      </div>

      <div className="mt-3 flex flex-wrap gap-2.5 text-[10px] text-[#647067]">
        <span className="inline-flex items-center gap-1">
          <span className="h-2.5 w-2.5 rounded-sm border border-[#DDE7D5] bg-white" /> Available
        </span>
        <span className="inline-flex items-center gap-1">
          <span className="h-2.5 w-2.5 rounded-sm bg-[#174B38]" /> Selected
        </span>
        <span className="inline-flex items-center gap-1">
          <span className="h-2.5 w-2.5 rounded-sm bg-amber-200" /> Pending
        </span>
        <span className="inline-flex items-center gap-1">
          <span className="h-2.5 w-2.5 rounded-sm bg-red-200" /> Booked/Blocked
        </span>
      </div>
    </div>
  )
}
