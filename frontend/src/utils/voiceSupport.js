/**
 * Voice-friendly readiness utility for future Hindi/Marathi/English voice search
 * using the browser's built-in Web Speech API (zero paid external APIs).
 */

export const SPEECH_LOCALES = {
  en: 'en-IN',
  hi: 'hi-IN',
  mr: 'mr-IN',
}

export function isVoiceSearchSupported() {
  return (
    typeof window !== 'undefined' &&
    ('SpeechRecognition' in window || 'webkitSpeechRecognition' in window)
  )
}

export function getSpeechLocale(lang) {
  return SPEECH_LOCALES[lang] || 'en-IN'
}

