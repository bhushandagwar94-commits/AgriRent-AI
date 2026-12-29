import { useEffect, useState } from 'react'
import { motion } from 'framer-motion'
import { BarChart3, Users, Tractor, CalendarCheck, MessageSquare, BookOpen, Database, Upload } from 'lucide-react'
import api from '../services/api'
import DashboardShell from '../components/DashboardShell'
import CountUp from '../components/reactbits/CountUp'
import { formatDateIN, formatINR } from '../utils/formatters'
import { AnimatedBanner, EASE_SMOOTH, FadeInSection, StaggerGrid, StaggerItem } from '../components/MotionPrimitives'
import { usePageSeo } from '../hooks/usePageSeo'

function DistributionChart({ title, rows }) {
  const max = Math.max(1, ...(rows || []).map((r) => r.count))
  return (
    <div className="agri-card rounded-2xl p-5">
      <h3 className="text-[16px] font-bold text-[#102C24]">{title}</h3>
      {!rows || rows.length === 0 ? (
        <p className="mt-3 text-xs text-[#737D75]">No data available.</p>
      ) : (
        <div className="mt-4 space-y-3">
          {rows.map((row) => (
            <div key={row.label} className="space-y-1">
              <div className="flex justify-between gap-2 text-[13px] font-medium text-[#202923]">
                <span className="truncate">{row.label}</span>
                <span className="shrink-0 font-bold text-[#102C24]">{row.count}</span>
              </div>
              <div className="h-2.5 w-full overflow-hidden rounded-full bg-[#DDE7D5]">
                <motion.div
                  initial={{ width: 0 }}
                  whileInView={{ width: `${Math.round((row.count / max) * 100)}%` }}
                  viewport={{ once: true }}
                  transition={{ duration: 0.6, ease: EASE_SMOOTH }}
                  className="h-full rounded-full agri-gradient-primary"
                />
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}

export default function AdminDashboard() {
  usePageSeo({
    title: 'Admin Dashboard | AgriRent AI',
    description: 'AgriRent AI platform administration and analytics.',
    path: '/admin',
    robots: 'noindex, nofollow',
  })
  const [stats, setStats] = useState(null)
  const [tab, setTab] = useState('analytics')
  const [users, setUsers] = useState([])
  const [equipment, setEquipment] = useState([])
  const [bookings, setBookings] = useState([])
  const [reviews, setReviews] = useState([])
  const [catalogItems, setCatalogItems] = useState([])
  const [catalogTotal, setCatalogTotal] = useState(0)
  const [catalogSearch, setCatalogSearch] = useState('')
  const [systemStatus, setSystemStatus] = useState(null)
  const [mlEval, setMlEval] = useState(null)
  const [researchData, setResearchData] = useState(null)
  const [importFile, setImportFile] = useState(null)
  const [importPreview, setImportPreview] = useState(null)
  const [lastBatchId, setLastBatchId] = useState('')
  const [message, setMessage] = useState('')

  const loadAll = () => {
    Promise.all([
      api.get('/api/admin/dashboard'),
      api.get('/api/admin/users'),
      api.get('/api/admin/equipment'),
      api.get('/api/admin/bookings'),
      api.get('/api/admin/reviews'),
      api.get('/api/admin/catalog', { params: { page: 1, page_size: 25, search: catalogSearch || undefined } }),
      api.get('/api/admin/system-status'),
      api.get('/api/recommendations/evaluation'),
      api.get('/api/admin/research-analytics'),
    ])
      .then(([sRes, uRes, eRes, bRes, rRes, cRes, sysRes, mlRes, resRes]) => {
        setStats(sRes.data)
        setUsers(uRes.data || [])
        setEquipment(eRes.data || [])
        setBookings(bRes.data || [])
        setReviews(rRes.data || [])
        setCatalogItems(cRes.data?.items || [])
        setCatalogTotal(cRes.data?.total || 0)
        setSystemStatus(sysRes.data || null)
        setMlEval(mlRes.data || null)
        setResearchData(resRes.data || null)
      })
      .catch(() => {})
  }

  useEffect(() => {
    loadAll()
  }, [])

  const toggleUser = async (id, current) => {
    try {
      await api.patch(`/api/admin/users/${id}/status`, { is_active: !current })
      setMessage('User status updated.')
      loadAll()
    } catch (err) {
      setMessage(err.response?.data?.detail || 'Could not update user.')
    }
  }

  const toggleEquipment = async (id, current) => {
    try {
      await api.patch(`/api/admin/equipment/${id}/status`, { is_active: !current })
      setMessage('Equipment listing status updated.')
      loadAll()
    } catch (err) {
      setMessage(err.response?.data?.detail || 'Could not update equipment.')
    }
  }

  const toggleReview = async (id, current) => {
    try {
      await api.patch(`/api/admin/reviews/${id}/visibility`, { is_visible: !current })
      setMessage('Review visibility updated.')
      loadAll()
    } catch (err) {
      setMessage(err.response?.data?.detail || 'Could not update review.')
    }
  }

  const toggleCatalogArchive = async (id, currentArchived) => {
    try {
      await api.patch(`/api/admin/catalog/${id}`, { is_archived: !currentArchived })
      setMessage(!currentArchived ? 'Catalogue item archived.' : 'Catalogue item restored.')
      loadAll()
    } catch (err) {
      setMessage(err.response?.data?.detail || 'Could not update catalogue item.')
    }
  }

  const handleImportPreview = async () => {
    if (!importFile) return
    const fd = new FormData()
    fd.append('file', importFile)
    try {
      const { data } = await api.post('/api/admin/catalog/import-file-preview', fd)
      setImportPreview(data)
      setMessage(`Preview ready: ${data.ready_to_import} ready, ${data.duplicates} duplicates, ${data.error_count} errors.`)
    } catch (err) {
      setMessage(err.response?.data?.detail || 'Could not preview import file.')
    }
  }

  const handleImportCommit = async () => {
    if (!importFile) return
    const fd = new FormData()
    fd.append('file', importFile)
    try {
      const { data } = await api.post('/api/admin/catalog/import-file-commit', fd)
      setLastBatchId(data.batch_id)
      setImportPreview(null)
      setMessage(`Imported ${data.inserted} items (Batch: ${data.batch_id}).`)
      loadAll()
    } catch (err) {
      setMessage(err.response?.data?.detail || 'Import commit failed.')
    }
  }

  const handleImportRollback = async () => {
    if (!lastBatchId) return
    try {
      const { data } = await api.post(`/api/admin/catalog/import-rollback/${lastBatchId}`)
      setMessage(`Rolled back ${data.rolled_back_records} records from ${data.batch_id}.`)
      setLastBatchId('')
      loadAll()
    } catch (err) {
      setMessage(err.response?.data?.detail || 'Rollback failed.')
    }
  }

  const navItems = [
    { key: 'analytics', label: 'Regional & Category Analytics', icon: BarChart3 },
    { key: 'catalog', label: 'Master Catalogue', icon: BookOpen, badge: catalogTotal },
    { key: 'system', label: 'Supabase, ML & Import', icon: Database },
    { key: 'users', label: 'Users', icon: Users, badge: users.length },
    { key: 'equipment', label: 'Equipment', icon: Tractor, badge: equipment.length },
    { key: 'bookings', label: 'Bookings', icon: CalendarCheck, badge: bookings.length },
    { key: 'reviews', label: 'Reviews', icon: MessageSquare, badge: reviews.length },
  ]

  return (
    <DashboardShell
      title="Administrator Control Panel"
      subtitle="India-wide regional analytics, user management, equipment approval, and booking monitoring."
      navItems={navItems}
      activeTab={tab}
      onTabChange={setTab}
    >
      {stats && (
        <StaggerGrid className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
          <StaggerItem>
            <div className="agri-card rounded-2xl p-5">
              <div className="text-[14px] text-[#737D75]">Registered Farmers</div>
              <div className="mt-1 text-3xl font-extrabold text-[#102C24]">
                <CountUp to={Number(stats.total_farmers) || 0} duration={1.2} />
              </div>
            </div>
          </StaggerItem>
          <StaggerItem>
            <div className="agri-card rounded-2xl p-5">
              <div className="text-[14px] text-[#737D75]">Owners / CHCs</div>
              <div className="mt-1 text-3xl font-extrabold text-[#102C24]">
                <CountUp to={Number(stats.total_owners) || 0} duration={1.2} />
              </div>
            </div>
          </StaggerItem>
          <StaggerItem>
            <div className="agri-card rounded-2xl p-5">
              <div className="text-[14px] text-[#737D75]">Equipment (Active / Total)</div>
              <div className="mt-1 text-3xl font-extrabold text-[#102C24]">
                <CountUp to={Number(stats.active_equipment) || 0} duration={1.2} /> / {stats.total_equipment}
              </div>
            </div>
          </StaggerItem>
          <StaggerItem>
            <div className="agri-card rounded-2xl p-5">
              <div className="text-[14px] text-[#737D75]">Active Rentals</div>
              <div className="mt-1 text-3xl font-extrabold text-[#174B38]">
                <CountUp to={Number(stats.active_rentals) || 0} duration={1.2} />
              </div>
            </div>
          </StaggerItem>
          <StaggerItem>
            <div className="agri-card rounded-2xl p-5">
              <div className="text-[14px] text-[#737D75]">Bookings (P / A / R)</div>
              <div className="mt-1 text-3xl font-extrabold text-[#102C24]">
                {stats.total_bookings}{' '}
                <span className="text-[14px] font-normal text-[#737D75]">
                  ({stats.pending_bookings} / {stats.approved_bookings} / {stats.rejected_bookings})
                </span>
              </div>
            </div>
          </StaggerItem>
        </StaggerGrid>
      )}

      <AnimatedBanner show={Boolean(message)}>
        <div className="rounded-xl border border-green-200 bg-green-50 px-4 py-2.5 text-sm text-green-900">
          {message}
        </div>
      </AnimatedBanner>

      {tab === 'analytics' && stats && (
        <FadeInSection className="grid gap-6 md:grid-cols-2 xl:grid-cols-3">
          <DistributionChart title="State-Wise Equipment Distribution" rows={stats.state_distribution} />
          <DistributionChart title="Top Districts Equipment Count" rows={stats.district_distribution} />
          <DistributionChart title="Equipment Category Analytics" rows={stats.category_distribution} />
        </FadeInSection>
      )}

      {tab === 'catalog' && (
        <div className="agri-card rounded-2xl p-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <h2 className="text-[18px] font-bold text-[#102C24]">
              Master Equipment Catalogue ({catalogTotal.toLocaleString('en-IN')} Variants)
            </h2>
            <div className="flex gap-2">
              <input
                type="text"
                placeholder="Search catalogue name, brand, model..."
                value={catalogSearch}
                onChange={(e) => setCatalogSearch(e.target.value)}
                className="agri-input min-h-[38px] w-64 py-1.5 text-sm"
              />
              <button type="button" onClick={loadAll} className="btn-primary min-h-[38px] px-4 py-1.5 text-sm">
                Search
              </button>
            </div>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full min-w-[680px] text-left text-[14px]">
              <thead className="border-b border-[#DDE7D5] text-xs uppercase text-[#737D75]">
                <tr>
                  <th className="py-2.5 pr-4">Name</th>
                  <th className="py-2.5 pr-4">Category</th>
                  <th className="py-2.5 pr-4">Brand / Variant</th>
                  <th className="py-2.5 pr-4">Fuel / Power</th>
                  <th className="py-2.5 pr-4">Status</th>
                  <th className="py-2.5">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#EFF5EE]">
                {catalogItems.map((c) => (
                  <tr key={c.id}>
                    <td className="py-3 pr-4 font-semibold text-[#102C24]">{c.name}</td>
                    <td className="py-3 pr-4 text-xs text-[#737D75]">{c.category} • {c.subcategory}</td>
                    <td className="py-3 pr-4 text-xs text-[#737D75]">{c.brand} • {c.model_variant}</td>
                    <td className="py-3 pr-4 text-xs">{c.fuel_type || c.power_rating || 'N/A'}</td>
                    <td className="py-3 pr-4 text-xs font-semibold">
                      {c.is_archived ? 'Archived' : c.is_published ? 'Published' : 'Draft'}
                    </td>
                    <td className="py-3">
                      <button
                        type="button"
                        onClick={() => toggleCatalogArchive(c.id, c.is_archived)}
                        className="rounded-lg border border-[#D1DDD1] px-2.5 py-1 text-xs font-medium text-[#102C24] hover:bg-[#EFF5EE]"
                      >
                        {c.is_archived ? 'Restore' : 'Archive'}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {tab === 'users' && (
        <div className="agri-card overflow-x-auto rounded-2xl p-5">
          <table className="w-full min-w-[600px] text-left text-[15px]">
            <thead className="border-b border-[#E3EAE3] text-xs uppercase text-[#647067]">
              <tr>
                <th className="py-2.5 pr-4">Name</th>
                <th className="py-2.5 pr-4">Email</th>
                <th className="py-2.5 pr-4">Role</th>
                <th className="py-2.5 pr-4">Status</th>
                <th className="py-2.5">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#EFF5EE]">
              {users.map((u) => (
                <tr key={u.id}>
                  <td className="py-3.5 pr-4 font-semibold text-[#14532D]">{u.full_name}</td>
                  <td className="py-3.5 pr-4 text-xs text-[#647067]">{u.email}</td>
                  <td className="py-3.5 pr-4 capitalize text-xs font-semibold">{u.role}</td>
                  <td className="py-3.5 pr-4 text-xs">{u.is_active ? 'Active' : 'Inactive'}</td>
                  <td className="py-3.5">
                    {u.role !== 'admin' && (
                      <button
                        type="button"
                        onClick={() => toggleUser(u.id, u.is_active)}
                        className="rounded-lg border border-[#D1DDD1] px-2.5 py-1 text-xs font-medium text-[#14532D] hover:bg-[#EFF5EE]"
                      >
                        {u.is_active ? 'Deactivate' : 'Activate'}
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === 'equipment' && (
        <div className="agri-card overflow-x-auto rounded-2xl p-5">
          <table className="w-full min-w-[640px] text-left text-[15px]">
            <thead className="border-b border-[#E3EAE3] text-xs uppercase text-[#647067]">
              <tr>
                <th className="py-2.5 pr-4">Name</th>
                <th className="py-2.5 pr-4">Category</th>
                <th className="py-2.5 pr-4">Location</th>
                <th className="py-2.5 pr-4">Price/Day</th>
                <th className="py-2.5 pr-4">Status</th>
                <th className="py-2.5">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#EFF5EE]">
              {equipment.map((eq) => (
                <tr key={eq.id}>
                  <td className="py-3.5 pr-4 font-semibold text-[#14532D]">{eq.name}</td>
                  <td className="py-3.5 pr-4 text-xs text-[#647067]">{eq.category_group} • {eq.category}</td>
                  <td className="py-3.5 pr-4 text-xs text-[#647067]">{eq.district}, {eq.state}</td>
                  <td className="py-3.5 pr-4 font-semibold">{formatINR(eq.rental_price_per_day)}</td>
                  <td className="py-3.5 pr-4 text-xs">{eq.is_active ? 'Active' : 'Deactivated'}</td>
                  <td className="py-3.5">
                    <button
                      type="button"
                      onClick={() => toggleEquipment(eq.id, eq.is_active)}
                      className="rounded-lg border border-[#D1DDD1] px-2.5 py-1 text-xs font-medium text-[#14532D] hover:bg-[#EFF5EE]"
                    >
                      {eq.is_active ? 'Deactivate' : 'Activate'}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === 'bookings' && (
        <div className="agri-card overflow-x-auto rounded-2xl p-5">
          <table className="w-full min-w-[640px] text-left text-[15px]">
            <thead className="border-b border-[#E3EAE3] text-xs uppercase text-[#647067]">
              <tr>
                <th className="py-2.5 pr-4">Equipment</th>
                <th className="py-2.5 pr-4">Farmer</th>
                <th className="py-2.5 pr-4">Owner</th>
                <th className="py-2.5 pr-4">Dates</th>
                <th className="py-2.5 pr-4">Total Cost</th>
                <th className="py-2.5">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#EFF5EE]">
              {bookings.map((b) => (
                <tr key={b.id}>
                  <td className="py-3.5 pr-4 font-semibold text-[#14532D]">{b.equipment_name}</td>
                  <td className="py-3.5 pr-4 text-xs text-[#647067]">{b.farmer_name}</td>
                  <td className="py-3.5 pr-4 text-xs text-[#647067]">{b.owner_name}</td>
                  <td className="py-3.5 pr-4 text-xs text-[#647067]">
                    {formatDateIN(b.start_date)} to {formatDateIN(b.end_date)}
                  </td>
                  <td className="py-3.5 pr-4 font-semibold">{formatINR(b.total_cost)}</td>
                  <td className="py-3.5 capitalize text-xs font-semibold">{b.status}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === 'reviews' && (
        <div className="agri-card overflow-x-auto rounded-2xl p-5">
          <table className="w-full min-w-[640px] text-left text-[15px]">
            <thead className="border-b border-[#E3EAE3] text-xs uppercase text-[#647067]">
              <tr>
                <th className="py-2.5 pr-4">Equipment</th>
                <th className="py-2.5 pr-4">Farmer</th>
                <th className="py-2.5 pr-4">Rating</th>
                <th className="py-2.5 pr-4">Comment</th>
                <th className="py-2.5 pr-4">Visibility</th>
                <th className="py-2.5">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#EFF5EE]">
              {reviews.map((r) => (
                <tr key={r.id}>
                  <td className="py-3.5 pr-4 font-semibold text-[#14532D]">{r.equipment_name}</td>
                  <td className="py-3.5 pr-4 text-xs text-[#647067]">{r.farmer_name}</td>
                  <td className="py-3.5 pr-4 text-xs font-semibold">{r.rating} / 5</td>
                  <td className="py-3.5 pr-4 text-xs max-w-xs truncate">{r.comment}</td>
                  <td className="py-3.5 pr-4 text-xs">{r.is_visible ? 'Visible' : 'Hidden'}</td>
                  <td className="py-3.5">
                    <button
                      type="button"
                      onClick={() => toggleReview(r.id, r.is_visible)}
                      className="rounded-lg border border-[#D1DDD1] px-2.5 py-1 text-xs font-medium text-[#14532D] hover:bg-[#EFF5EE]"
                    >
                      {r.is_visible ? 'Hide' : 'Show'}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === 'system' && (
        <div className="space-y-6">
          <div className="grid gap-6 lg:grid-cols-2">
            <div className="agri-card rounded-2xl p-6">
              <h3 className="text-[17px] font-bold text-[#102C24]">Database & Supabase Connection Status</h3>
              {systemStatus ? (
                <div className="mt-4 space-y-2 text-sm text-[#202923]">
                  <p>
                    <strong>Connection Mode:</strong>{' '}
                    <span className="rounded-full bg-[#DDE7D5] px-2.5 py-0.5 text-xs font-semibold text-[#102C24]">
                      {systemStatus.supabase.connection_status}
                    </span>
                  </p>
                  <p><strong>Database Dialect:</strong> {systemStatus.supabase.database_dialect}</p>
                  <p><strong>Storage Backend:</strong> {systemStatus.supabase.storage_backend}</p>
                  <p>
                    <strong>Master Catalogue:</strong> {systemStatus.catalog.total_records} total (
                    {systemStatus.catalog.verified_records} verified reference, {systemStatus.catalog.unverified_records} pending/unverified)
                  </p>
                </div>
              ) : (
                <p className="mt-3 text-sm text-[#737D75]">Loading system status...</p>
              )}
            </div>

            <div className="agri-card rounded-2xl p-6">
              <h3 className="text-[17px] font-bold text-[#102C24]">ML Engine & Honest Evaluation</h3>
              {mlEval ? (
                <div className="mt-4 space-y-2 text-sm text-[#202923]">
                  <p><strong>Recommender:</strong> {mlEval.model_version}</p>
                  <p>
                    <strong>Synthetic Demo Metrics:</strong> P@3={mlEval.synthetic_benchmark.metrics['precision@3']},
                    R@3={mlEval.synthetic_benchmark.metrics['recall@3']},
                    HR@3={mlEval.synthetic_benchmark.metrics['hit_rate@3']},
                    Coverage={mlEval.synthetic_benchmark.metrics['recommendation_coverage']}
                  </p>
                  {researchData?.ml_analytics?.classification?.metrics && (
                    <p>
                      <strong>Classifier ({researchData.ml_analytics.classification.best_algorithm}):</strong>{' '}
                      Acc={researchData.ml_analytics.classification.metrics.accuracy},
                      F1={researchData.ml_analytics.classification.metrics.f1_weighted}{' '}
                      (Trained: {researchData.ml_analytics.last_trained_at?.slice(0, 10)})
                    </p>
                  )}
                  <p className="text-xs text-amber-800">{mlEval.synthetic_benchmark.disclaimer}</p>
                  <p>
                    <strong>Real Telemetry:</strong> {mlEval.real_usage_telemetry.total_recommendation_queries} queries,{' '}
                    {mlEval.real_usage_telemetry.total_feedback_records} feedback records ({mlEval.real_usage_telemetry.production_accuracy_status})
                  </p>
                </div>
              ) : (
                <p className="mt-3 text-sm text-[#737D75]">Loading ML evaluation...</p>
              )}
            </div>
          </div>

          {researchData && (
            <div className="grid gap-6 lg:grid-cols-2">
              <div className="agri-card rounded-2xl p-6">
                <h3 className="text-[17px] font-bold text-[#102C24]">Dataset Analytics (CSV & External Sources)</h3>
                <div className="mt-3 grid grid-cols-2 gap-3 text-xs text-[#202923]">
                  <div className="rounded-xl bg-[#FAFAF6] p-3 border border-[#DDE7D5]">
                    <div className="text-[#737D75]">SQL Master Catalogue</div>
                    <div className="text-lg font-extrabold text-[#102C24]">{researchData.dataset_analytics.sql_catalog_records}</div>
                  </div>
                  <div className="rounded-xl bg-[#FAFAF6] p-3 border border-[#DDE7D5]">
                    <div className="text-[#737D75]">GoI FARMECH Records</div>
                    <div className="text-lg font-extrabold text-[#174B38]">{researchData.dataset_analytics.external_farmech_records}</div>
                  </div>
                  <div className="rounded-xl bg-[#FAFAF6] p-3 border border-[#DDE7D5]">
                    <div className="text-[#737D75]">Cleaned Combined CSV</div>
                    <div className="text-lg font-extrabold text-[#102C24]">{researchData.dataset_analytics.cleaned_combined_records}</div>
                  </div>
                  <div className="rounded-xl bg-[#FAFAF6] p-3 border border-[#DDE7D5]">
                    <div className="text-[#737D75]">Duplicates Removed</div>
                    <div className="text-lg font-extrabold text-[#102C24]">{researchData.dataset_analytics.duplicates_removed}</div>
                  </div>
                </div>
              </div>

              <div className="agri-card rounded-2xl p-6">
                <h3 className="text-[17px] font-bold text-[#102C24]">Marketplace Analytics (Live SQL)</h3>
                <div className="mt-3 grid grid-cols-2 gap-3 text-xs text-[#202923]">
                  <div className="rounded-xl bg-[#FAFAF6] p-3 border border-[#DDE7D5]">
                    <div className="text-[#737D75]">Registered Farmers / Owners</div>
                    <div className="text-lg font-extrabold text-[#102C24]">
                      {researchData.marketplace_analytics.registered_farmers} / {researchData.marketplace_analytics.registered_owners}
                    </div>
                  </div>
                  <div className="rounded-xl bg-[#FAFAF6] p-3 border border-[#DDE7D5]">
                    <div className="text-[#737D75]">Owner vs Demo Listings</div>
                    <div className="text-lg font-extrabold text-[#174B38]">
                      {researchData.marketplace_analytics.actual_owner_listings} / {researchData.marketplace_analytics.demo_listings}
                    </div>
                  </div>
                  <div className="rounded-xl bg-[#FAFAF6] p-3 border border-[#DDE7D5]">
                    <div className="text-[#737D75]">Total Bookings</div>
                    <div className="text-lg font-extrabold text-[#102C24]">{researchData.marketplace_analytics.total_bookings}</div>
                  </div>
                  <div className="rounded-xl bg-[#FAFAF6] p-3 border border-[#DDE7D5]">
                    <div className="text-[#737D75]">Completed Rentals</div>
                    <div className="text-lg font-extrabold text-[#102C24]">{researchData.marketplace_analytics.completed_rentals}</div>
                  </div>
                </div>
              </div>
            </div>
          )}

          <div className="agri-card rounded-2xl p-6">
            <h3 className="flex items-center gap-2 text-[17px] font-bold text-[#102C24]">
              <Upload className="h-5 w-5 text-[#174B38]" />
              CSV / JSON Catalogue Import (Preview, Commit & Rollback)
            </h3>
            <p className="mt-1 text-xs text-[#647067]">
              Imported records are added to the reference catalogue only (pending review) and never automatically converted into rental listings.
            </p>
            <div className="mt-4 flex flex-wrap items-center gap-3">
              <input
                type="file"
                accept=".csv,.json"
                onChange={(e) => setImportFile(e.target.files?.[0] || null)}
                className="text-sm text-[#202923]"
              />
              <button
                type="button"
                onClick={handleImportPreview}
                disabled={!importFile}
                className="rounded-xl border border-[#174B38] px-4 py-2 text-xs font-semibold text-[#174B38] hover:bg-[#EFF5EE] disabled:opacity-50"
              >
                Preview File
              </button>
              <button
                type="button"
                onClick={handleImportCommit}
                disabled={!importFile}
                className="btn-lime px-4 py-2 text-xs disabled:opacity-50"
              >
                Commit Import
              </button>
              {lastBatchId && (
                <button
                  type="button"
                  onClick={handleImportRollback}
                  className="rounded-xl border border-red-300 bg-red-50 px-4 py-2 text-xs font-semibold text-red-700 hover:bg-red-100"
                >
                  Rollback {lastBatchId}
                </button>
              )}
            </div>
            {importPreview && (
              <div className="mt-4 rounded-xl border border-[#DDE7D5] bg-[#FAFAF6] p-4 text-xs">
                <p className="font-semibold text-[#102C24]">
                  Total: {importPreview.total} | Ready: {importPreview.ready_to_import} | Duplicates: {importPreview.duplicates} | Errors: {importPreview.error_count}
                </p>
                {importPreview.errors?.length > 0 && (
                  <ul className="mt-2 list-disc pl-5 text-red-700">
                    {importPreview.errors.slice(0, 5).map((e) => (
                      <li key={`${e.row}-${e.error}`}>Row {e.row} ({e.name}): {e.error}</li>
                    ))}
                  </ul>
                )}
              </div>
            )}
          </div>
        </div>
      )}
    </DashboardShell>
  )
}
