import { Link, useLocation } from 'react-router-dom'
import { BookOpen, Home, LayoutDashboard, Sparkles, Tractor } from 'lucide-react'
import { useAuth } from '../context/AuthContext'

export default function MobileBottomNav() {
  const { pathname } = useLocation()
  const { user } = useAuth()

  const accountPath =
    user?.role === 'admin'
      ? '/admin'
      : user?.role === 'owner'
        ? '/owner'
        : user?.role === 'farmer'
          ? '/farmer'
          : '/login'

  const items = [
    { to: '/', label: 'Home', icon: Home, match: (p) => p === '/' },
    { to: '/equipment', label: 'Rentals', icon: Tractor, match: (p) => p.startsWith('/equipment') },
    { to: '/recommend', label: 'AI Find', icon: Sparkles, match: (p) => p.startsWith('/recommend') },
    { to: '/catalog', label: 'Catalog', icon: BookOpen, match: (p) => p.startsWith('/catalog') },
    {
      to: accountPath,
      label: user ? 'Dashboard' : 'Login',
      icon: LayoutDashboard,
      match: (p) => ['/farmer', '/owner', '/admin', '/login', '/register'].includes(p),
    },
  ]

  return (
    <nav
      aria-label="Mobile bottom navigation"
      className="fixed bottom-0 left-0 right-0 z-30 border-t border-[#DDE7D5] bg-white/95 backdrop-blur-md pb-[env(safe-area-inset-bottom)] md:hidden"
    >
      <div className="grid grid-cols-5">
        {items.map((item) => {
          const Icon = item.icon
          const active = item.match(pathname)
          return (
            <Link
              key={item.to}
              to={item.to}
              className={`flex min-h-[56px] flex-col items-center justify-center gap-0.5 px-1 text-[10.5px] font-semibold transition ${
                active ? 'text-[#102C24]' : 'text-[#647067] hover:text-[#174B38]'
              }`}
            >
              <span
                className={`flex h-7 w-10 items-center justify-center rounded-full transition ${
                  active ? 'bg-[#B7E36A] text-[#102C24]' : ''
                }`}
              >
                <Icon className="h-4 w-4" />
              </span>
              <span className="truncate">{item.label}</span>
            </Link>
          )
        })}
      </div>
    </nav>
  )
}
