import i18n from 'i18next'
import { initReactI18next } from 'react-i18next'

import en from './locales/en.json'
import hi from './locales/hi.json'
import mr from './locales/mr.json'

const savedLang = localStorage.getItem('agrirent_lang') || 'en'
const initialLang = ['en', 'hi', 'mr'].includes(savedLang) ? savedLang : 'en'

i18n.use(initReactI18next).init({
  resources: {
    en: { translation: en },
    hi: { translation: hi },
    mr: { translation: mr },
  },
  lng: initialLang,
  fallbackLng: 'en',
  interpolation: {
    escapeValue: false,
  },
})

document.documentElement.lang = initialLang

i18n.on('languageChanged', (lng) => {
  localStorage.setItem('agrirent_lang', lng)
  document.documentElement.lang = lng
})

export default i18n

