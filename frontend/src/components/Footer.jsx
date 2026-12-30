import { Link } from 'react-router-dom'
import { Download, Tractor } from 'lucide-react'
import { useLanguage } from '../context/LanguageContext'
import { usePwaInstall } from '../hooks/usePwaInstall'

export default function Footer() {
  const { t } = useLanguage()
  const { isInstalled, triggerInstall } = usePwaInstall()

  return (
    <footer className="border-t border-white/10 bg-[#102C24] text-[#DDE7D5]">
      <div className="mx-auto grid max-w-7xl gap-8 px-4 py-14 sm:grid-cols-2 lg:grid-cols-4 sm:px-6 lg:px-8">
        <div>
          <div className="flex items-center gap-2.5 text-base font-extrabold text-white">
            <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-[#174B38] border border-[#B7E36A]/30">
              <Tractor className="h-4 w-4 text-[#B7E36A]" />
            </span>
            <span>{t('brandIndia')}</span>
          </div>
          <p className="mt-3.5 text-sm text-[#DDE7D5]/80 leading-relaxed">{t('footer.desc')}</p>
        </div>

        <div>
          <h3 className="text-sm font-bold text-[#B7E36A] uppercase tracking-wider">
            {t('footer.platform')}
          </h3>
          <ul className="mt-3.5 space-y-2.5 text-sm text-[#DDE7D5]/85">
            <li><Link to="/" className="transition hover:text-[#B7E36A]">{t('nav.home')}</Link></li>
            <li><Link to="/equipment" className="transition hover:text-[#B7E36A]">{t('nav.browse')}</Link></li>
            <li><Link to="/recommend" className="transition hover:text-[#B7E36A]">{t('nav.recommend')}</Link></li>
            <li><Link to="/login" className="transition hover:text-[#B7E36A]">{t('nav.login')}</Link></li>
            {!isInstalled && (
              <li>
                <button
                  type="button"
                  onClick={triggerInstall}
                  className="inline-flex items-center gap-1.5 font-semibold text-[#B7E36A] transition hover:underline"
                >
                  <Download className="h-3.5 w-3.5" /> Install AgriRent App
                </button>
              </li>
            )}
          </ul>
        </div>

        <div>
          <h3 className="text-sm font-bold text-[#B7E36A] uppercase tracking-wider">
            {t('footer.support')}
          </h3>
          <ul className="mt-3.5 space-y-2.5 text-sm text-[#DDE7D5]/85">
            <li><Link to="/register" className="transition hover:text-[#B7E36A]">{t('nav.register')}</Link></li>
            <li>{t('footer.email')}</li>
            <li>{t('footer.helpline')}</li>
          </ul>
        </div>

        <div>
          <h3 className="text-sm font-bold text-[#B7E36A] uppercase tracking-wider">
            {t('footer.academic')}
          </h3>
          <p className="mt-3.5 text-sm text-[#DDE7D5]/85">{t('footer.degree')}</p>
          <p className="mt-2 text-xs text-[#737D75]">
            {t('footer.copyright', { year: new Date().getFullYear() })}
          </p>
        </div>
      </div>
    </footer>
  )
}
