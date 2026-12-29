import { useEffect, useState } from 'react'
import { Plus, Trash2, Edit2, Star, IndianRupee, LayoutDashboard, Tractor, CalendarCheck, MessageSquare } from 'lucide-react'
import api from '../services/api'
import { useAuth } from '../context/AuthContext'
import DashboardShell from '../components/DashboardShell'
import CountUp from '../components/reactbits/CountUp'
import { EQUIPMENT_CATEGORIES_BY_GROUP, INDIA_STATES_AND_DISTRICTS } from '../data/indiaRegions'
import { formatDateIN, formatINR } from '../utils/formatters'
import { AnimatedBanner, FadeInSection, StaggerGrid, StaggerItem } from '../components/MotionPrimitives'
import { usePageSeo } from '../hooks/usePageSeo'

const EMPTY_FORM = {
  name: '',
  category_group: 'Land preparation',
  category: 'Tractor',
  description: '',
  image_url: '',
  gallery_images: [],
  rental_price_per_day: '',
  min_land_size: '0.5',
  max_land_capacity: '',
  horsepower: '',
  tank_capacity_litres: '',
  village: '',
  taluka: '',
  district: 'Wardha',
  state: 'Maharashtra',
  pin_code: '',
  is_available: true,
  supported_crops: 'Cotton, Soybean',
  supported_activities: 'Land Preparation, Soil Preparation',
}

export default function OwnerDashboard() {
  usePageSeo({
    title: 'Owner Dashboard | AgriRent AI',
    description: 'Manage your agricultural machinery listings and rental requests.',
    path: '/owner',
    robots: 'noindex, nofollow',
  })
  const { user } = useAuth()
  const [listings, setListings] = useState([])
  const [bookings, setBookings] = useState([])
  const [reviews, setReviews] = useState([])
  const [showForm, setShowForm] = useState(false)
  const [editingId, setEditingId] = useState(null)
  const [form, setForm] = useState(EMPTY_FORM)
  const [message, setMessage] = useState('')
  const [uploading, setUploading] = useState(false)
  const [activeTab, setActiveTab] = useState('overview')

  const loadAll = () => {
    Promise.all([
      api.get('/api/equipment/my'),
      api.get('/api/bookings/owner'),
      api.get('/api/reviews/owner'),
    ])
      .then(([eqRes, bkRes, rvRes]) => {
        setListings(eqRes.data || [])
        setBookings(bkRes.data || [])
        setReviews(rvRes.data || [])
      })
      .catch(() => {})
  }

  useEffect(() => {
    loadAll()
  }, [])

  const handleImageUpload = async (e) => {
    const files = Array.from(e.target.files || [])
    if (files.length === 0) return

    const allowedTypes = ['image/jpeg', 'image/png', 'image/webp']
    const maxBytes = 5 * 1024 * 1024
    for (const file of files) {
      if (!allowedTypes.includes(file.type)) {
        setMessage('Invalid file type. Please upload JPG, JPEG, PNG, or WebP images.')
        return
      }
      if (file.size > maxBytes) {
        setMessage(`"${file.name}" exceeds 5 MB limit.`)
        return
      }
    }

    setUploading(true)
    try {
      const uploadedUrls = []
      for (const file of files) {
        const fd = new FormData()
        fd.append('file', file)
        const { data } = await api.post('/api/equipment/upload-image', fd, {
          headers: { 'Content-Type': 'multipart/form-data' },
        })
        uploadedUrls.push(data.image_url)
      }
      setForm((p) => {
        const combined = Array.from(new Set([...(p.gallery_images || []), ...uploadedUrls]))
        return {
          ...p,
          image_url: p.image_url || combined[0] || '',
          gallery_images: combined,
        }
      })
      setMessage(`${uploadedUrls.length} photo(s) uploaded successfully.`)
    } catch (err) {
      setMessage(err.response?.data?.detail || 'Image upload failed.')
    } finally {
      setUploading(false)
    }
  }

  const removePhoto = (urlToRemove) => {
    setForm((p) => {
      const nextGallery = (p.gallery_images || []).filter((u) => u !== urlToRemove)
      return {
        ...p,
        gallery_images: nextGallery,
        image_url: p.image_url === urlToRemove ? nextGallery[0] || '' : p.image_url,
      }
    })
  }

  const handleSaveEquipment = async (e) => {
    e.preventDefault()
    const payload = {
      name: form.name,
      category_group: form.category_group,
      category: form.category,
      description: form.description,
      image_url: form.image_url || form.gallery_images?.[0] || null,
      gallery_images: form.gallery_images || [],
      rental_price_per_day: Number(form.rental_price_per_day),
      min_land_size: Number(form.min_land_size),
      max_land_capacity: Number(form.max_land_capacity),
      horsepower: form.horsepower ? Number(form.horsepower) : null,
      tank_capacity_litres: form.tank_capacity_litres ? Number(form.tank_capacity_litres) : null,
      village: form.village,
      taluka: form.taluka || form.village,
      district: form.district,
      state: form.state,
      pin_code: form.pin_code || null,
      is_available: Boolean(form.is_available),
      supported_crops: form.supported_crops.split(',').map((s) => s.trim()).filter(Boolean),
      supported_activities: form.supported_activities.split(',').map((s) => s.trim()).filter(Boolean),
    }

    try {
      if (editingId) {
        await api.put(`/api/equipment/${editingId}`, payload)
        setMessage('Equipment updated successfully.')
      } else {
        await api.post('/api/equipment', payload)
        setMessage('New equipment added successfully.')
      }
      setShowForm(false)
      setEditingId(null)
      setForm(EMPTY_FORM)
      loadAll()
    } catch (err) {
      setMessage(err.response?.data?.detail || 'Failed to save equipment.')
    }
  }

  const startEdit = (item) => {
    setEditingId(item.id)
    setForm({
      name: item.name,
      category_group: item.category_group || 'Land preparation',
      category: item.category,
      description: item.description,
      image_url: item.image_url || '',
      gallery_images:
        item.gallery_images && item.gallery_images.length > 0
          ? item.gallery_images
          : item.image_url
            ? [item.image_url]
            : [],
      rental_price_per_day: String(item.rental_price_per_day),
      min_land_size: String(item.min_land_size),
      max_land_capacity: String(item.max_land_capacity),
      horsepower: item.horsepower ? String(item.horsepower) : '',
      tank_capacity_litres: item.tank_capacity_litres ? String(item.tank_capacity_litres) : '',
      village: item.village,
      taluka: item.taluka || '',
      district: item.district,
      state: item.state,
      pin_code: item.pin_code || '',
      is_available: item.is_available,
      supported_crops: item.supported_crops.join(', '),
      supported_activities: item.supported_activities.join(', '),
    })
    setShowForm(true)
  }

  const handleDelete = async (id) => {
    if (!window.confirm('Delete this equipment listing?')) return
    try {
      await api.delete(`/api/equipment/${id}`)
      setMessage('Equipment deleted.')
      loadAll()
    } catch (err) {
      setMessage(err.response?.data?.detail || 'Failed to delete equipment.')
    }
  }

  const handleBookingStatus = async (bookingId, status) => {
    try {
      await api.patch(`/api/bookings/${bookingId}/status`, { status })
      setMessage(`Booking marked as ${status}.`)
      loadAll()
    } catch (err) {
      setMessage(err.response?.data?.detail || 'Failed to update booking status.')
    }
  }

  const pendingCount = bookings.filter((b) => b.status === 'pending').length
  const completedBookings = bookings.filter((b) => b.status === 'completed')
  const totalEarnings = completedBookings.reduce((sum, b) => sum + Number(b.total_cost || 0), 0)
  const categoryOptions = EQUIPMENT_CATEGORIES_BY_GROUP[form.category_group] || []

  const navItems = [
    { key: 'overview', label: 'Overview', icon: LayoutDashboard },
    { key: 'bookings', label: 'Booking Requests', icon: CalendarCheck, badge: pendingCount || bookings.length },
    { key: 'listings', label: 'My Equipment', icon: Tractor, badge: listings.length },
    { key: 'reviews', label: 'Reviews', icon: MessageSquare, badge: reviews.length },
  ]

  return (
    <DashboardShell
      title="Equipment Owner / CHC Dashboard"
      subtitle={`Welcome, ${user?.full_name || ''}`}
      actions={
        <button
          type="button"
          onClick={() => {
            setEditingId(null)
            setForm(EMPTY_FORM)
            setShowForm((v) => !v)
          }}
          className="btn-lime min-h-[42px] px-4 py-2 text-[14px]"
        >
          <Plus className="h-4 w-4" />
          Add Equipment
        </button>
      }
      navItems={navItems}
      activeTab={activeTab}
      onTabChange={setActiveTab}
    >
      <StaggerGrid className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StaggerItem>
          <div className="agri-card rounded-2xl p-5">
            <div className="text-[14px] font-medium text-[#737D75]">Total Listed Equipment</div>
            <div className="mt-1 text-3xl font-extrabold text-[#102C24]">
              <CountUp to={listings.length} duration={1.1} />
            </div>
          </div>
        </StaggerItem>
        <StaggerItem>
          <div className="agri-card rounded-2xl p-5">
            <div className="text-[14px] font-medium text-[#737D75]">Pending Requests</div>
            <div className="mt-1 text-3xl font-extrabold text-amber-600">
              <CountUp to={pendingCount} duration={1.1} />
            </div>
          </div>
        </StaggerItem>
        <StaggerItem>
          <div className="agri-card rounded-2xl p-5">
            <div className="text-[14px] font-medium text-[#737D75]">Completed Rentals</div>
            <div className="mt-1 text-3xl font-extrabold text-[#174B38]">
              <CountUp to={completedBookings.length} duration={1.1} />
            </div>
          </div>
        </StaggerItem>
        <StaggerItem>
          <div className="agri-card rounded-2xl p-5">
            <div className="flex items-center gap-1 text-[14px] font-medium text-[#737D75]">
              <IndianRupee className="h-4 w-4 text-[#174B38]" /> Completed Rental Earnings
            </div>
            <div className="mt-1 text-3xl font-extrabold text-[#102C24]">{formatINR(totalEarnings)}</div>
          </div>
        </StaggerItem>
      </StaggerGrid>

      <AnimatedBanner show={Boolean(message)}>
        <div className="rounded-xl border border-green-200 bg-green-50 px-4 py-2.5 text-sm text-green-900">
          {message}
        </div>
      </AnimatedBanner>

      {showForm && (
        <form onSubmit={handleSaveEquipment} className="luxury-card rounded-2xl p-6 space-y-4">
          <h2 className="text-lg font-bold">
            {editingId ? 'Edit Equipment Listing' : 'Add New Equipment'}
          </h2>
          <div className="grid gap-4 sm:grid-cols-3">
            <input
              required
              placeholder="Equipment Name"
              value={form.name}
              onChange={(e) => setForm((p) => ({ ...p, name: e.target.value }))}
              className="rounded-lg border border-[#D8D0C0] bg-[#FAF8F5] px-3 py-2 text-sm"
            />
            <select
              value={form.category_group}
              onChange={(e) => {
                const grp = e.target.value
                setForm((p) => ({
                  ...p,
                  category_group: grp,
                  category: EQUIPMENT_CATEGORIES_BY_GROUP[grp]?.[0] || '',
                }))
              }}
              className="rounded-lg border border-[#D8D0C0] bg-[#FAF8F5] px-3 py-2 text-sm"
            >
              {Object.keys(EQUIPMENT_CATEGORIES_BY_GROUP).map((g) => (
                <option key={g} value={g}>{g}</option>
              ))}
            </select>
            <select
              value={form.category}
              onChange={(e) => setForm((p) => ({ ...p, category: e.target.value }))}
              className="rounded-lg border border-[#D8D0C0] bg-[#FAF8F5] px-3 py-2 text-sm"
            >
              {categoryOptions.map((c) => (
                <option key={c} value={c}>{c}</option>
              ))}
            </select>

            <input
              type="number"
              required
              min="1"
              placeholder="Rental Price / Day (₹)"
              value={form.rental_price_per_day}
              onChange={(e) => setForm((p) => ({ ...p, rental_price_per_day: e.target.value }))}
              className="rounded-lg border border-[#D8D0C0] bg-[#FAF8F5] px-3 py-2 text-sm"
            />
            <input
              type="number"
              step="0.5"
              min="0.1"
              required
              placeholder="Min Land Size (acres)"
              value={form.min_land_size}
              onChange={(e) => setForm((p) => ({ ...p, min_land_size: e.target.value }))}
              className="rounded-lg border border-[#D8D0C0] bg-[#FAF8F5] px-3 py-2 text-sm"
            />
            <input
              type="number"
              step="0.5"
              min="0.5"
              required
              placeholder="Max Capacity (acres/day)"
              value={form.max_land_capacity}
              onChange={(e) => setForm((p) => ({ ...p, max_land_capacity: e.target.value }))}
              className="rounded-lg border border-[#D8D0C0] bg-[#FAF8F5] px-3 py-2 text-sm"
            />

            <input
              type="number"
              min="1"
              placeholder="Tractor / Engine Power (HP, optional)"
              value={form.horsepower}
              onChange={(e) => setForm((p) => ({ ...p, horsepower: e.target.value }))}
              className="rounded-lg border border-[#D8D0C0] bg-[#FAF8F5] px-3 py-2 text-sm"
            />
            <input
              type="number"
              min="1"
              placeholder="Tank Capacity (Litres, optional)"
              value={form.tank_capacity_litres}
              onChange={(e) => setForm((p) => ({ ...p, tank_capacity_litres: e.target.value }))}
              className="rounded-lg border border-[#D8D0C0] bg-[#FAF8F5] px-3 py-2 text-sm"
            />
            <select
              value={form.state}
              onChange={(e) => setForm((p) => ({ ...p, state: e.target.value, district: '' }))}
              className="rounded-lg border border-[#D8D0C0] bg-[#FAF8F5] px-3 py-2 text-sm"
            >
              {Object.keys(INDIA_STATES_AND_DISTRICTS).map((s) => (
                <option key={s} value={s}>{s}</option>
              ))}
            </select>

            <input
              required
              placeholder="District"
              value={form.district}
              onChange={(e) => setForm((p) => ({ ...p, district: e.target.value }))}
              className="rounded-lg border border-[#D8D0C0] bg-[#FAF8F5] px-3 py-2 text-sm"
            />
            <input
              placeholder="Taluka / Tehsil"
              value={form.taluka}
              onChange={(e) => setForm((p) => ({ ...p, taluka: e.target.value }))}
              className="rounded-lg border border-[#D8D0C0] bg-[#FAF8F5] px-3 py-2 text-sm"
            />
            <input
              required
              placeholder="Village"
              value={form.village}
              onChange={(e) => setForm((p) => ({ ...p, village: e.target.value }))}
              className="rounded-lg border border-[#D8D0C0] bg-[#FAF8F5] px-3 py-2 text-sm"
            />
            <input
              maxLength={6}
              placeholder="PIN Code"
              value={form.pin_code}
              onChange={(e) => setForm((p) => ({ ...p, pin_code: e.target.value }))}
              className="rounded-lg border border-[#D8D0C0] bg-[#FAF8F5] px-3 py-2 text-sm"
            />
            <label className="flex items-center gap-2 rounded-lg border border-[#E8E2D5] bg-[#FAF8F5] px-3 py-2 text-sm sm:col-span-2">
              <input
                type="checkbox"
                checked={form.is_available}
                onChange={(e) => setForm((p) => ({ ...p, is_available: e.target.checked }))}
                className="h-4 w-4 accent-[#143326]"
              />
              Available for Rent
            </label>
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <input
              required
              placeholder="Supported Crops (comma separated, e.g. Cotton, Soybean)"
              value={form.supported_crops}
              onChange={(e) => setForm((p) => ({ ...p, supported_crops: e.target.value }))}
              className="rounded-lg border border-[#D8D0C0] bg-[#FAF8F5] px-3 py-2 text-sm"
            />
            <input
              required
              placeholder="Supported Activities (comma separated, e.g. Land Preparation, Sowing)"
              value={form.supported_activities}
              onChange={(e) => setForm((p) => ({ ...p, supported_activities: e.target.value }))}
              className="rounded-lg border border-[#D8D0C0] bg-[#FAF8F5] px-3 py-2 text-sm"
            />
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <textarea
              required
              minLength={10}
              rows={2}
              placeholder="Equipment description..."
              value={form.description}
              onChange={(e) => setForm((p) => ({ ...p, description: e.target.value }))}
              className="rounded-lg border border-[#D8D0C0] bg-[#FAF8F5] px-3 py-2 text-sm"
            />
            <div className="space-y-2">
              <label className="block text-xs font-medium text-slate-700">
                Upload Equipment Photos (Multiple JPG/PNG/WEBP, max 5 MB each)
              </label>
              <input
                type="file"
                multiple
                accept=".jpg,.jpeg,.png,.webp,image/jpeg,image/png,image/webp"
                onChange={handleImageUpload}
                className="text-xs"
              />
              {uploading && <p className="text-xs text-slate-500">Uploading photos...</p>}
              {(form.gallery_images || []).length > 0 && (
                <div className="flex flex-wrap gap-2 pt-1">
                  {form.gallery_images.map((url, idx) => (
                    <div key={url + idx} className="relative h-16 w-20 overflow-hidden rounded-lg border border-[#D8D0C0]">
                      <img src={url} alt={`Preview ${idx + 1}`} className="h-full w-full object-cover" />
                      <button
                        type="button"
                        onClick={() => removePhoto(url)}
                        title="Remove photo"
                        className="absolute right-0.5 top-0.5 rounded bg-black/70 px-1 text-[10px] text-white hover:bg-red-700"
                      >
                        ×
                      </button>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>

          <div className="flex gap-2">
            <button type="submit" className="rounded-xl bg-[#143326] px-5 py-2 text-sm font-semibold text-white hover:bg-[#1B4332]">
              {editingId ? 'Update Listing' : 'Create Listing'}
            </button>
            <button type="button" onClick={() => setShowForm(false)} className="rounded-xl border border-[#D8D0C0] bg-white px-4 py-2 text-sm">
              Cancel
            </button>
          </div>
        </form>
      )}

      {(activeTab === 'overview' || activeTab === 'bookings') && (
      <section className="agri-card rounded-2xl p-6">
        <h2 className="text-[20px] font-bold">Incoming Booking Requests ({bookings.length})</h2>
        {bookings.length === 0 ? (
          <p className="mt-3 text-[15px] text-[#647067]">No booking requests received yet.</p>
        ) : (
          <div className="mt-4 overflow-x-auto">
            <table className="w-full min-w-[640px] text-left text-[15px]">
              <thead className="border-b border-[#E3EAE3] text-xs uppercase text-[#647067]">
                <tr>
                  <th className="py-2.5 pr-4">Equipment</th>
                  <th className="py-2.5 pr-4">Farmer</th>
                  <th className="py-2.5 pr-4">Dates (DD-MM-YYYY)</th>
                  <th className="py-2.5 pr-4">Total Cost</th>
                  <th className="py-2.5 pr-4">Status</th>
                  <th className="py-2.5">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#EFF5EE]">
                {bookings.map((b) => (
                  <tr key={b.id}>
                    <td className="py-3.5 pr-4 font-semibold text-[#14532D]">{b.equipment_name}</td>
                    <td className="py-3.5 pr-4 text-xs text-[#17231B]">
                      {b.farmer_name}
                      {b.farmer_phone ? ` (${b.farmer_phone})` : ''}
                    </td>
                    <td className="py-3.5 pr-4 text-xs text-[#647067]">
                      {formatDateIN(b.start_date)} to {formatDateIN(b.end_date)} ({b.total_days}d)
                    </td>
                    <td className="py-3.5 pr-4 font-semibold text-[#14532D]">{formatINR(b.total_cost)}</td>
                    <td className="py-3.5 pr-4 capitalize text-xs font-semibold">{b.status}</td>
                    <td className="py-3.5 flex gap-2">
                      {b.status === 'pending' && (
                        <>
                          <button
                            type="button"
                            onClick={() => handleBookingStatus(b.id, 'approved')}
                            className="rounded-lg bg-[#16A34A] px-2.5 py-1 text-xs font-semibold text-white hover:bg-[#15803D]"
                          >
                            Approve
                          </button>
                          <button
                            type="button"
                            onClick={() => handleBookingStatus(b.id, 'rejected')}
                            className="rounded-lg border border-red-300 px-2.5 py-1 text-xs font-semibold text-red-700 hover:bg-red-50"
                          >
                            Reject
                          </button>
                        </>
                      )}
                      {b.status === 'approved' && (
                        <button
                          type="button"
                          onClick={() => handleBookingStatus(b.id, 'completed')}
                          className="rounded-lg bg-[#14532D] px-2.5 py-1 text-xs font-semibold text-white hover:bg-[#166534]"
                        >
                          Mark Completed
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
      )}

      {/* Manage Listings */}
      {(activeTab === 'overview' || activeTab === 'listings') && (
      <section className="agri-card rounded-2xl p-6">
        <h2 className="text-[20px] font-bold">My Equipment Listings ({listings.length})</h2>
        <div className="mt-4 overflow-x-auto">
          <table className="w-full min-w-[640px] text-left text-[15px]">
            <thead className="border-b border-[#E3EAE3] text-xs uppercase text-[#647067]">
              <tr>
                <th className="py-2.5 pr-4">Name</th>
                <th className="py-2.5 pr-4">Group / Type</th>
                <th className="py-2.5 pr-4">Price/Day</th>
                <th className="py-2.5 pr-4">Capacity</th>
                <th className="py-2.5 pr-4">Availability</th>
                <th className="py-2.5">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#EFF5EE]">
              {listings.map((item) => (
                <tr key={item.id}>
                  <td className="py-3.5 pr-4 font-semibold text-[#14532D]">{item.name}</td>
                  <td className="py-3.5 pr-4 text-xs text-[#647067]">{item.category_group} • {item.category}</td>
                  <td className="py-3.5 pr-4 font-semibold">{formatINR(item.rental_price_per_day)}</td>
                  <td className="py-3.5 pr-4 text-xs text-[#647067]">{item.max_land_capacity} {item.capacity_unit}</td>
                  <td className="py-3.5 pr-4 text-xs font-semibold">
                    <span className={item.is_available ? 'text-[#16A34A]' : 'text-red-700'}>
                      {item.is_available ? 'Available' : 'Unavailable'}
                    </span>
                  </td>
                  <td className="py-3.5 flex gap-2">
                    <button
                      type="button"
                      onClick={() => startEdit(item)}
                      className="inline-flex items-center gap-1 rounded-lg border border-[#D1DDD1] px-2.5 py-1 text-xs font-medium text-[#14532D] hover:bg-[#EFF5EE]"
                    >
                      <Edit2 className="h-3.5 w-3.5" /> Edit
                    </button>
                    <button
                      type="button"
                      onClick={() => handleDelete(item.id)}
                      className="inline-flex items-center gap-1 rounded-lg border border-red-200 px-2.5 py-1 text-xs font-medium text-red-700 hover:bg-red-50"
                    >
                      <Trash2 className="h-3.5 w-3.5" /> Delete
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
      )}

      {/* Customer Reviews */}
      {(activeTab === 'overview' || activeTab === 'reviews') && (
      <section className="agri-card rounded-2xl p-6">
        <h2 className="text-[20px] font-bold">Customer Reviews ({reviews.length})</h2>
        {reviews.length === 0 ? (
          <p className="mt-3 text-[15px] text-[#647067]">No reviews received yet.</p>
        ) : (
          <div className="mt-4 space-y-3">
            {reviews.map((r) => (
              <div key={r.id} className="rounded-xl border border-[#E3EAE3] bg-[#F8FAF7] p-4">
                <div className="flex items-center justify-between text-sm">
                  <span className="font-semibold text-[#14532D]">{r.equipment_name}</span>
                  <span className="inline-flex items-center gap-1 text-xs font-semibold text-[#17231B]">
                    <Star className="h-3.5 w-3.5 fill-[#EAB308] text-[#EAB308]" />
                    {r.rating}/5
                  </span>
                </div>
                <p className="mt-1 text-sm text-[#17231B]">{r.comment}</p>
                <p className="mt-1 text-xs text-[#647067]">By {r.farmer_name}</p>
              </div>
            ))}
          </div>
        )}
      </section>
      )}
    </DashboardShell>
  )
}
