import { useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { AnimatePresence, motion } from 'framer-motion'
import { Menu, Tractor, X, User, LogOut, Sparkles, Globe, Download } from 'lucide-react'
import PillNav from './reactbits/PillNav'
import { useAuth } from '../context/AuthContext'
import { useLanguage } from '../context/LanguageContext'
import { usePwaInstall } from '../hooks/usePwaInstall'

function PillRouterLink({ href, ...rest }) {
  return <Link to={href || '/'} {...rest} />
}

export default function Navbar() {
  const { user, logout } = useAuth()
  const { lang, setLang, t } = useLanguage()
  const { isInstalled, triggerInstall } = usePwaInstall()
  const navigate = useNavigate()
  const { pathname } = useLocation()
  const [open, setOpen] = useState(false)

  const dashboardPath =
    user?.role === 'admin'
      ? '/admin'
      : user?.role === 'owner'
        ? '/owner'
        : '/farmer'

  const handleLogout = () => {
    logout()
    setOpen(false)
    navigate('/')
  }

  const activeNavHref =
    pathname.startsWith('/equipment') || pathname.startsWith('/catalog')
      ? '/equipment'
      : pathname === '/recommend'
        ? '/recommend'
        : '/'

  const navItems = [
    { label: t('nav.home'), href: '/' },
    { label: t('nav.browse'), href: '/equipment' },
    { label: t('nav.recommend'), href: '/recommend' },
  ]

  return (
    <header className="sticky top-0 z-40 border-b border-white/10 bg-[#102C24]/95 backdrop-blur-md">
      <div className="mx-auto flex h-16 sm:h-[74px] max-w-7xl items-center justify-between gap-2 px-3 sm:px-6 lg:px-8">
        <Link to="/" className="flex min-w-0 items-center gap-2.5 sm:gap-3 text-lg sm:text-xl font-extrabold text-white">
          <span className="flex h-9 w-9 sm:h-10 sm:w-10 shrink-0 items-center justify-center rounded-xl border border-[#B7E36A]/35 bg-[#174B38] shadow-sm">
            <Tractor className="h-5 w-5 text-[#B7E36A]" />
          </span>
          <span className="truncate tracking-tight font-['Manrope']">{t('brand')}</span>
        </Link>

        <div className="hidden lg:block">
          <PillNav
            items={navItems}
            activeHref={activeNavHref}
            linkComponent={PillRouterLink}
            theme="dark"
            layout="center"
            size="md"
            surface="solid"
            itemStyle="pill"
            hoverEffect="fill"
            indicator="dot"
            barColor="#174B38"
            highlightColor="#B7E36A"
            highlightTextColor="#102C24"
            textColor="#DDE7D5"
            collapse="never"
            intro={false}
            style={{
              '--pn-surface': '#102C24',
              '--pn-solid': '#143b2e',
              '--pn-edge': 'rgba(183, 227, 106, 0.22)',
              '--pn-tile': 'linear-gradient(180deg, #1a523e 0%, #133b2d 100%)',
              '--pn-tile-rim':
                'inset 0 0 0 1px rgba(183, 227, 106, 0.14), inset 0 1px 0 rgba(255, 255, 255, 0.08)',
              '--pn-pill': 'linear-gradient(180deg, #B7E36A 0%, #a5d854 100%)',
              '--pn-pill-ink': '#102C24',
              '--pn-dot': '#B7E36A',
              '--pn-strong': '#FFFFFF',
            }}
          />
        </div>

        <div className="hidden items-center gap-3 lg:flex">
          {!isInstalled && (
            <button
              type="button"
              onClick={triggerInstall}
              className="inline-flex min-h-[42px] items-center gap-1.5 rounded-xl border border-[#B7E36A]/35 bg-[#174B38]/80 px-3 text-[14px] font-semibold text-[#B7E36A] transition hover:bg-[#174B38]"
              title="Install AgriRent AI App"
            >
              <Download className="h-4 w-4" />
              <span>Install App</span>
            </button>
          )}
          <div className="flex min-h-[42px] items-center gap-1.5 rounded-xl border border-white/15 bg-[#174B38] px-3 text-[15px]">
            <Globe className="h-4 w-4 text-[#B7E36A]" />
            <select
              aria-label="Select Language"
              value={lang}
              onChange={(e) => setLang(e.target.value)}
              className="cursor-pointer bg-transparent font-semibold text-white focus:outline-none [&>option]:bg-[#102C24] [&>option]:text-white"
            >
              <option value="en">English</option>
              <option value="hi">हिंदी</option>
              <option value="mr">मराठी</option>
            </select>
          </div>

          {user ? (
            <>
              <Link
                to={dashboardPath}
                className="inline-flex min-h-[42px] items-center gap-1.5 rounded-xl border border-[#B7E36A]/40 bg-[#174B38] px-4 text-[15px] font-semibold text-[#B7E36A] transition hover:bg-[#1d5b44]"
              >
                <User className="h-4 w-4" />
                {t('nav.dashboard')} ({user.role})
              </Link>
              <button
                type="button"
                onClick={handleLogout}
                className="inline-flex min-h-[42px] items-center gap-1.5 rounded-xl border border-white/20 bg-white/5 px-4 text-[15px] font-medium text-[#DDE7D5] transition hover:bg-white/10 hover:text-white"
              >
                <LogOut className="h-4 w-4" />
                {t('nav.logout')}
              </button>
            </>
          ) : (
            <>
              <Link
                to="/login"
                className="inline-flex min-h-[42px] items-center rounded-xl border border-white/20 px-4 text-[15px] font-semibold text-white transition hover:bg-white/10"
              >
                {t('nav.login')}
              </Link>
              <Link
                to="/register"
                className="btn-lime min-h-[42px] rounded-xl px-5 text-[15px]"
              >
                {t('nav.register')}
              </Link>
            </>
          )}
        </div>

        <button
          type="button"
          className="rounded-xl p-2.5 text-white transition hover:bg-white/10 lg:hidden"
          onClick={() => setOpen((v) => !v)}
          aria-label="Toggle navigation menu"
        >
          {open ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
        </button>
      </div>

      <AnimatePresence>
        {open && (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: 'auto' }}
            exit={{ opacity: 0, height: 0 }}
            transition={{ duration: 0.22 }}
            className="overflow-hidden border-t border-white/10 bg-[#102C24] px-4 py-4 lg:hidden"
          >
            <div className="flex flex-col gap-3 text-[15px] font-medium text-[#DDE7D5]">
              <Link to="/" onClick={() => setOpen(false)} className="rounded-xl px-3 py-2 hover:bg-[#174B38] hover:text-white">
                {t('nav.home')}
              </Link>
              <Link to="/equipment" onClick={() => setOpen(false)} className="rounded-xl px-3 py-2 hover:bg-[#174B38] hover:text-white">
                {t('nav.browse')}
              </Link>
              <Link
                to="/recommend"
                onClick={() => setOpen(false)}
                className="inline-flex items-center gap-1.5 rounded-xl px-3 py-2 font-semibold text-[#B7E36A] hover:bg-[#174B38]"
              >
                <Sparkles className="h-4 w-4 text-[#B7E36A]" />
                {t('nav.recommend')}
              </Link>
              <div className="flex items-center justify-between gap-2 px-3 py-1">
                <div className="flex items-center gap-2">
                  <Globe className="h-4 w-4 text-[#B7E36A]" />
                  <select
                    aria-label="Mobile Language Selector"
                    value={lang}
                    onChange={(e) => setLang(e.target.value)}
                    className="rounded-lg border border-white/15 bg-[#174B38] px-3 py-1.5 text-sm font-semibold text-white"
                  >
                    <option value="en">English</option>
                    <option value="hi">हिंदी</option>
                    <option value="mr">मराठी</option>
                  </select>
                </div>
                {!isInstalled && (
                  <button
                    type="button"
                    onClick={() => {
                      setOpen(false)
                      triggerInstall()
                    }}
                    className="inline-flex items-center gap-1.5 rounded-xl border border-[#B7E36A]/45 bg-[#174B38] px-3 py-1.5 text-xs font-bold text-[#B7E36A]"
                  >
                    <Download className="h-3.5 w-3.5" /> Install App
                  </button>
                )}
              </div>
              <hr className="border-white/10" />
              {user ? (
                <>
                  <Link
                    to={dashboardPath}
                    onClick={() => setOpen(false)}
                    className="rounded-xl bg-[#174B38] px-3 py-2.5 font-semibold text-[#B7E36A]"
                  >
                    {t('nav.dashboard')} ({user.role})
                  </Link>
                  <button
                    type="button"
                    onClick={handleLogout}
                    className="rounded-xl px-3 py-2 text-left font-medium text-red-300 hover:bg-white/5"
                  >
                    {t('nav.logout')}
                  </button>
                </>
              ) : (
                <div className="flex gap-2.5 pt-1">
                  <Link
                    to="/login"
                    onClick={() => setOpen(false)}
                    className="flex-1 rounded-xl border border-white/25 py-2.5 text-center font-semibold text-white hover:bg-white/10"
                  >
                    {t('nav.login')}
                  </Link>
                  <Link
                    to="/register"
                    onClick={() => setOpen(false)}
                    className="btn-lime flex-1 min-h-[42px]"
                  >
                    {t('nav.register')}
                  </Link>
                </div>
              )}
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </header>
  )
}
