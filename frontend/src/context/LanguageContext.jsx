import { createContext, useContext } from 'react'
import { useTranslation } from 'react-i18next'

const LanguageContext = createContext(null)

export function LanguageProvider({ children }) {
  const { t, i18n } = useTranslation()
  const lang = ['en', 'hi', 'mr'].includes(i18n.language) ? i18n.language : 'en'

  const setLang = (nextLang) => {
    if (['en', 'hi', 'mr'].includes(nextLang)) {
      i18n.changeLanguage(nextLang)
    }
  }

  const getLocalizedField = (obj, field) => {
    if (!obj) return ''
    if (lang === 'hi' && obj[`${field}_hi`]) return obj[`${field}_hi`]
    if (lang === 'mr' && obj[`${field}_mr`]) return obj[`${field}_mr`]
    return obj[field] || ''
  }

  return (
    <LanguageContext.Provider value={{ lang, setLang, t, getLocalizedField }}>
      {children}
    </LanguageContext.Provider>
  )
}

export function useLanguage() {
  const ctx = useContext(LanguageContext)
  if (!ctx) throw new Error('useLanguage must be used inside LanguageProvider')
  return ctx
}
