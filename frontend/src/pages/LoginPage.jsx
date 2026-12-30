import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { useLanguage } from '../context/LanguageContext'
import { usePageSeo } from '../hooks/usePageSeo'

export default function LoginPage() {
  usePageSeo({
    title: 'Login | AgriRent AI',
    description: 'Sign in to your AgriRent AI Farmer, Equipment Owner, or Admin account.',
    path: '/login',
    robots: 'noindex, nofollow',
  })
  const { login } = useAuth()
  const { t } = useLanguage()
  const navigate = useNavigate()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    setSubmitting(true)
    try {
      const user = await login(email, password)
      if (user.role === 'admin') navigate('/admin')
      else if (user.role === 'owner') navigate('/owner')
      else navigate('/farmer')
    } catch (err) {
      setError(err.response?.data?.detail || t('auth.loginError'))
    } finally {
      setSubmitting(false)
    }
  }

  const fillDemo = (demoEmail, demoPassword) => {
    setEmail(demoEmail)
    setPassword(demoPassword)
  }

  return (
    <div className="mx-auto max-w-md px-3 py-8 sm:px-6 sm:py-14">
      <div className="agri-card rounded-2xl p-5 sm:p-8">
        <h1 className="text-[28px] sm:text-[32px] font-bold">{t('auth.loginTitle')}</h1>
        <p className="mt-1.5 text-[15px] text-[#647067]">{t('auth.loginSub')}</p>

        {error && (
          <div className="mt-4 rounded-xl border border-red-200 bg-red-50 px-3.5 py-2.5 text-sm text-red-700">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="mt-6 space-y-4">
          <div>
            <label className="agri-label">{t('auth.email')}</label>
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="farmer@agrirent.in"
              className="agri-input"
            />
          </div>
          <div>
            <label className="agri-label">{t('auth.password')}</label>
            <input
              type="password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder={t('auth.passwordPlaceholder')}
              className="agri-input"
            />
          </div>
        <button
            type="submit"
            disabled={submitting}
            className="btn-lime w-full text-[16px] disabled:opacity-60"
          >
            {submitting ? t('auth.signingIn') : t('auth.loginBtn')}
          </button>
        </form>

        <div className="mt-6 rounded-xl border border-[#DDE7D5] bg-[#F5F3E9] p-4">
          <p className="text-xs font-semibold text-[#102C24]">{t('auth.demoAccounts')}</p>
          <div className="mt-2.5 flex flex-wrap gap-2">
            <button
              type="button"
              onClick={() => fillDemo('farmer@agrirent.in', 'Farmer@123')}
              className="rounded-lg border border-[#174B38]/25 bg-white px-2.5 py-1.5 text-xs font-semibold text-[#102C24] transition hover:bg-[#DDE7D5]"
            >
              {t('auth.demoFarmer')}
            </button>
            <button
              type="button"
              onClick={() => fillDemo('owner1@agrirent.in', 'Owner@123')}
              className="rounded-lg border border-[#174B38]/25 bg-white px-2.5 py-1.5 text-xs font-semibold text-[#102C24] transition hover:bg-[#DDE7D5]"
            >
              {t('auth.demoOwner')}
            </button>
            <button
              type="button"
              onClick={() => fillDemo('admin@agrirent.in', 'Admin@123')}
              className="rounded-lg border border-[#C8D6BE] bg-white px-2.5 py-1.5 text-xs font-semibold text-[#737D75] transition hover:bg-[#DDE7D5]"
            >
              {t('auth.demoAdmin')}
            </button>
          </div>
        </div>

        <p className="mt-6 text-center text-[15px] text-[#737D75]">
          {t('auth.noAccount')}{' '}
          <Link to="/register" className="font-semibold text-[#174B38] hover:underline">
            {t('auth.registerHere')}
          </Link>
        </p>
      </div>
    </div>
  )
}
