import { AgriParticlesBackground } from './AgriBackground'

export default function DashboardShell({
  title,
  subtitle,
  actions = null,
  navItems = [],
  activeTab,
  onTabChange,
  children,
}) {
  return (
    <div className="mx-auto max-w-7xl px-3 py-5 sm:px-6 sm:py-8 lg:px-8 space-y-6">
      <div className="relative overflow-hidden flex flex-wrap items-center justify-between gap-4 rounded-2xl bg-[#102C24] p-4 sm:p-7 text-white shadow-md">
        <AgriParticlesBackground />
        <div className="relative z-10 min-w-0">
          <h1 className="text-[22px] sm:text-[34px] font-extrabold text-white leading-tight">{title}</h1>
          {subtitle && <p className="mt-1.5 text-[15px] text-[#DDE7D5]">{subtitle}</p>}
        </div>
        {actions && <div className="relative z-10 flex flex-wrap items-center gap-3">{actions}</div>}
      </div>

      <div className="grid gap-6 lg:grid-cols-12 items-start">
        {navItems.length > 0 && (
          <aside className="lg:col-span-3 lg:sticky lg:top-24 min-w-0">
            <nav
              aria-label="Dashboard sections"
              className="flex gap-2 overflow-x-auto rounded-2xl border border-[#174B38] bg-[#102C24] p-3 shadow-md lg:flex-col lg:overflow-visible"
            >
              {navItems.map((item) => {
                const Icon = item.icon
                const isActive = activeTab === item.key
                return (
                  <button
                    key={item.key}
                    type="button"
                    onClick={() => onTabChange(item.key)}
                    className={`flex shrink-0 items-center justify-between gap-3 rounded-xl px-3.5 py-2.5 text-left text-[15px] font-semibold transition ${
                      isActive
                        ? 'bg-[#B7E36A] text-[#102C24] font-bold shadow-xs'
                        : 'text-[#DDE7D5] hover:bg-[#174B38] hover:text-white'
                    }`}
                  >
                    <span className="flex items-center gap-2.5 whitespace-nowrap">
                      {Icon && (
                        <Icon
                          className={`h-4 w-4 shrink-0 ${
                            isActive ? 'text-[#102C24]' : 'text-[#B7E36A]'
                          }`}
                        />
                      )}
                      {item.label}
                    </span>
                    {typeof item.badge !== 'undefined' && (
                      <span
                        className={`rounded-full px-2 py-0.5 text-xs font-bold ${
                          isActive
                            ? 'bg-[#102C24]/15 text-[#102C24]'
                            : 'bg-[#174B38] text-[#B7E36A]'
                        }`}
                      >
                        {item.badge}
                      </span>
                    )}
                  </button>
                )
              })}
            </nav>
          </aside>
        )}

        <div className={`${navItems.length > 0 ? 'lg:col-span-9' : 'lg:col-span-12'} min-w-0 space-y-6`}>
          {children}
        </div>
      </div>
    </div>
  )
}
