import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { AnimatePresence, motion } from 'framer-motion'
import {
  Bot,
  Calendar,
  Camera,
  ChevronUp,
  Maximize2,
  Mic,
  MicOff,
  Minimize2,
  Minus,
  Scale,
  Send,
  Sparkles,
  Tractor,
  Trash2,
  X,
  ArrowRight,
  MapPin,
  CheckCircle2,
} from 'lucide-react'
import api from '../services/api'
import { useLanguage } from '../context/LanguageContext'
import { formatINR } from '../utils/formatters'
import { getSpeechLocale, isVoiceSearchSupported } from '../utils/voiceSupport'

const WELCOME_BY_LANG = {
  en: 'Namaste! Welcome to AgriRent AI. How can I help you with your farming equipment needs today?',
  hi: 'नमस्ते! AgriRent AI में आपका स्वागत है। आज मैं आपकी खेती के उपकरण की जरूरतों में कैसे मदद कर सकता हूँ?',
  mr: 'नमस्कार! AgriRent AI मध्ये तुमचे स्वागत आहे. आज मी तुमच्या शेतीच्या अवजारांच्या गरजांसाठी कशी मदत करू शकतो?',
}

const QUICK_ACTIONS = {
  en: [
    { label: 'Tractor for 5 acres of soybean', query: 'Tractor for 5 acres of soybean' },
    { label: 'Rotavator under ₹1500 per day', query: 'Rotavator under ₹1500 per day' },
    { label: 'Compare two pumps', query: 'Compare two water pumps' },
    { label: 'Help with booking', query: 'How to book equipment?' },
  ],
  hi: [
    { label: '5 एकड़ सोयाबीन के लिए ट्रैक्टर', query: '5 एकड़ सोयाबीन के लिए ट्रैक्टर' },
    { label: '₹1500/दिन में रोटावेटर', query: '₹1500/दिन में रोटावेटर' },
    { label: 'दो पंप की तुलना करें', query: 'दो पानी के पंप की तुलना करें' },
    { label: 'बुकिंग सहायता', query: 'उपकरण कैसे बुक करें?' },
  ],
  mr: [
    { label: '५ एकर सोयाबीनसाठी ट्रॅक्टर', query: '५ एकर सोयाबीनसाठी ट्रॅक्टर' },
    { label: 'रोटावेटर भाड्याने हवा', query: 'रोटावेटर भाड्याने हवा' },
    { label: 'पंपांची तुलना करा', query: 'दोन पाण्याच्या पंपांची तुलना करा' },
    { label: 'बुकिंग मदत', query: 'अवजारे बुक कसे करायचे?' },
  ],
}

const PLACEHOLDER_BY_LANG = {
  en: 'Ask about tractors, pumps, sprayers, prices...',
  hi: 'ट्रैक्टर, पंप, स्प्रेयर या किराया पूछें...',
  mr: 'ट्रॅक्टर, पंप, फवारणी यंत्र किंवा भाडे विचारा...',
}

function nowTime() {
  return new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
}

export default function FarmerAssistantWidget() {
  const { lang: appLang } = useLanguage()
  const [chatLang, setChatLang] = useState(appLang || 'en')
  const [isOpen, setIsOpen] = useState(false)
  const [isMinimized, setIsMinimized] = useState(false)
  const [isMaximized, setIsMaximized] = useState(false)
  const [showTooltip, setShowTooltip] = useState(false)
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [isListening, setIsListening] = useState(false)
  const [voiceNotice, setVoiceNotice] = useState('')
  const [compareIds, setCompareIds] = useState([])
  const [context, setContext] = useState({})
  const [messages, setMessages] = useState([
    {
      id: 'welcome',
      role: 'assistant',
      content: WELCOME_BY_LANG[appLang] || WELCOME_BY_LANG.en,
      time: nowTime(),
      results: [],
      comparison: [],
      actions: [],
      followUps: [],
    },
  ])

  const endRef = useRef(null)
  const fileInputRef = useRef(null)
  const recognitionRef = useRef(null)
  const voiceSupported = isVoiceSearchSupported()

  useEffect(() => {
    setChatLang(appLang || 'en')
  }, [appLang])

  useEffect(() => {
    if (isOpen && !isMinimized) {
      endRef.current?.scrollIntoView({ behavior: 'smooth' })
    }
  }, [messages, loading, isOpen, isMinimized])

  const handleClear = () => {
    setContext({})
    setCompareIds([])
    setMessages([
      {
        id: `welcome-${Date.now()}`,
        role: 'assistant',
        content: WELCOME_BY_LANG[chatLang] || WELCOME_BY_LANG.en,
        time: nowTime(),
        results: [],
        comparison: [],
        actions: [],
        followUps: [],
      },
    ])
  }

  const toggleCompareId = (id) => {
    setCompareIds((prev) => {
      if (prev.includes(id)) return prev.filter((x) => x !== id)
      if (prev.length >= 3) return [...prev.slice(1), id]
      return [...prev, id]
    })
  }

  const stopVoiceInput = () => {
    try {
      recognitionRef.current?.stop()
    } catch {
      // ignore stop errors
    }
    setIsListening(false)
  }

  const handleVoiceInput = () => {
    if (isListening) {
      stopVoiceInput()
      return
    }
    setVoiceNotice('')
    const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition
    if (!SpeechRec) {
      setVoiceNotice('Voice input is not supported in this browser. Please type your message.')
      return
    }
    try {
      const rec = new SpeechRec()
      recognitionRef.current = rec
      rec.lang = getSpeechLocale(chatLang)
      rec.interimResults = false
      rec.maxAlternatives = 1
      setIsListening(true)
      rec.onresult = (event) => {
        const transcript = event.results?.[0]?.[0]?.transcript || ''
        if (transcript) {
          setInput((prev) => (prev ? `${prev} ${transcript}` : transcript))
        }
      }
      rec.onerror = (event) => {
        setIsListening(false)
        if (event?.error === 'not-allowed' || event?.error === 'service-not-allowed') {
          setVoiceNotice('Microphone permission denied. Allow mic access or type your message.')
        } else if (event?.error === 'no-speech') {
          setVoiceNotice('No speech detected. Try speaking clearly or type below.')
        } else {
          setVoiceNotice('Speech recognition unavailable (requires browser & internet support).')
        }
      }
      rec.onend = () => {
        setIsListening(false)
        recognitionRef.current = null
      }
      rec.start()
    } catch {
      setIsListening(false)
      setVoiceNotice('Could not start voice input. Please type your message.')
    }
  }

  const handleImageUpload = async (e) => {
    const file = e.target.files?.[0]
    e.target.value = ''
    if (!file || loading) return
    const userMsg = {
      id: `u-img-${Date.now()}`,
      role: 'user',
      content: `Uploaded image: ${file.name}`,
      time: nowTime(),
    }
    setMessages((prev) => [...prev, userMsg])
    setLoading(true)
    try {
      const fd = new FormData()
      fd.append('file', file)
      const { data } = await api.post(`/api/assistant/identify-image?lang=${chatLang}`, fd)
      setMessages((prev) => [
        ...prev,
        {
          id: `a-img-${Date.now()}`,
          role: 'assistant',
          content: data.message,
          time: nowTime(),
          results: [],
          comparison: [],
          actions: [],
          followUps: [],
        },
      ])
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          id: `err-img-${Date.now()}`,
          role: 'assistant',
          content: err.response?.data?.detail || 'Could not process the uploaded image.',
          time: nowTime(),
          results: [],
          comparison: [],
          actions: [],
          followUps: [],
        },
      ])
    } finally {
      setLoading(false)
    }
  }

  const sendMessage = async (textToSend) => {
    const trimmed = (textToSend || '').trim()
    if (!trimmed || loading) return

    const userMsg = {
      id: `u-${Date.now()}`,
      role: 'user',
      content: trimmed,
      time: nowTime(),
    }
    const nextHistory = [...messages, userMsg]
    setMessages(nextHistory)
    setInput('')
    setLoading(true)

    try {
      const { data } = await api.post('/api/assistant/chat', {
        message: trimmed,
        lang: chatLang,
        history: nextHistory.slice(-8).map((m) => ({ role: m.role, content: m.content })),
        context,
      })

      setContext(data.context || {})
      if (data.lang && data.lang !== chatLang) {
        setChatLang(data.lang)
      }
      setMessages((prev) => [
        ...prev,
        {
          id: `a-${Date.now()}`,
          role: 'assistant',
          content: data.reply,
          time: nowTime(),
          results: data.results || [],
          comparison: data.comparison || [],
          actions: data.actions || [],
          followUps: data.follow_up_suggestions || [],
        },
      ])
    } catch {
      const fallbackText =
        chatLang === 'hi'
          ? 'क्षमा करें, अभी सहायक सेवा से संपर्क नहीं हो पा रहा है। कृपया "उपकरण खोजें" या "AI सुझाव" पेज का उपयोग करें।'
          : chatLang === 'mr'
            ? 'क्षमस्व, सध्या सहाय्यक सेवेशी संपर्क होऊ शकला नाही. कृपया "अवजारे पहा" किंवा "AI शिफारस" पेज वापरा.'
            : 'Sorry, the assistant could not reach the server right now. You can browse equipment or open AI Recommendations directly.'
      setMessages((prev) => [
        ...prev,
        {
          id: `err-${Date.now()}`,
          role: 'assistant',
          content: fallbackText,
          time: nowTime(),
          results: [],
          actions: [
            { label: 'Browse Equipment', url: '/equipment' },
            { label: 'AI Recommendations', url: '/recommend' },
          ],
          followUps: [],
        },
      ])
    } finally {
      setLoading(false)
    }
  }

  const quickList = QUICK_ACTIONS[chatLang] || QUICK_ACTIONS.en

  return (
    <div className="fixed bottom-20 right-3 z-50 md:bottom-6 md:right-6">
      <AnimatePresence>
        {isOpen && (
          <motion.div
            initial={{ opacity: 0, y: 18, scale: 0.96 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: 18, scale: 0.96 }}
            transition={{ duration: 0.22, ease: [0.22, 1, 0.36, 1] }}
            role="dialog"
            aria-label="AgriRent Farmer Assistant"
            className={`mb-3 flex flex-col overflow-hidden rounded-[20px] border border-[#DDE7D5] bg-[#F5F3E9] shadow-2xl ${
              isMinimized
                ? 'w-[calc(100vw-24px)] sm:w-[396px] h-auto'
                : isMaximized
                  ? 'w-[calc(100vw-24px)] sm:w-[500px] h-[75dvh] max-h-[calc(100dvh-108px)] sm:h-[620px] sm:max-h-[660px]'
                  : 'w-[calc(100vw-24px)] sm:w-[396px] h-[68dvh] max-h-[calc(100dvh-108px)] sm:h-[540px] sm:max-h-[600px]'
            }`}
          >
            {/* Header */}
            <div
              onClick={() => {
                if (isMinimized) setIsMinimized(false)
              }}
              className={`flex shrink-0 items-center justify-between gap-2 bg-[#102C24] px-3 py-3 text-white ${
                isMinimized ? 'cursor-pointer hover:bg-[#14392e]' : ''
              }`}
            >
              <div className="flex flex-1 items-center gap-2 min-w-0">
                <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl border border-[#B7E36A]/40 bg-[#174B38] text-[#B7E36A]">
                  <Bot className="h-4 w-4" />
                </span>
                <div className="min-w-0 flex-1">
                  <div className="truncate text-[12.5px] font-bold leading-tight text-white">
                    AgriRent Farmer Assistant
                  </div>
                  <div className="flex items-center gap-1.5 truncate text-[10.5px] text-[#B7E36A]">
                    <span className="h-1.5 w-1.5 shrink-0 rounded-full bg-[#B7E36A]" />
                    <span className="truncate">
                      {isMinimized ? 'Click to expand' : 'Online • EN / हिं / म'}
                    </span>
                  </div>
                </div>
              </div>

              <div
                className="flex shrink-0 items-center gap-0.5"
                onClick={(e) => e.stopPropagation()}
              >
                {!isMinimized && (
                  <>
                    <select
                      aria-label="Assistant Language"
                      value={chatLang}
                      onChange={(e) => setChatLang(e.target.value)}
                      className="rounded-lg border border-white/20 bg-[#174B38] px-1.5 py-1 text-[11px] font-semibold text-white focus:outline-none"
                    >
                      <option value="en">EN</option>
                      <option value="hi">हिंदी</option>
                      <option value="mr">मराठी</option>
                    </select>
                    <button
                      type="button"
                      onClick={handleClear}
                      title="Clear conversation"
                      aria-label="Clear conversation"
                      className="rounded-lg p-1 text-[#DDE7D5] transition hover:bg-white/10 hover:text-white"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </>
                )}
                <button
                  type="button"
                  onClick={() => {
                    setIsMaximized((v) => !v)
                    setIsMinimized(false)
                  }}
                  title={isMaximized ? 'Restore size' : 'Maximize chat'}
                  aria-label={isMaximized ? 'Restore size' : 'Maximize chat'}
                  className="hidden sm:inline-flex rounded-lg p-1 text-[#DDE7D5] transition hover:bg-white/10 hover:text-white"
                >
                  {isMaximized ? <Minimize2 className="h-3.5 w-3.5" /> : <Maximize2 className="h-3.5 w-3.5" />}
                </button>
                <button
                  type="button"
                  onClick={() => setIsMinimized((v) => !v)}
                  title={isMinimized ? 'Expand chat' : 'Minimize chat'}
                  aria-label={isMinimized ? 'Expand chat' : 'Minimize chat'}
                  className="rounded-lg p-1 text-[#DDE7D5] transition hover:bg-white/10 hover:text-white"
                >
                  {isMinimized ? <ChevronUp className="h-4 w-4" /> : <Minus className="h-4 w-4" />}
                </button>
                <button
                  type="button"
                  onClick={() => setIsOpen(false)}
                  title="Close chat"
                  aria-label="Close chat"
                  className="rounded-lg p-1.5 text-[#DDE7D5] transition hover:bg-white/10 hover:text-white"
                >
                  <X className="h-4 w-4" />
                </button>
              </div>
            </div>

            {!isMinimized && (
              <>
                {/* Quick Action Chips */}
                <div className="flex shrink-0 gap-1.5 overflow-x-auto border-b border-[#DDE7D5] bg-white px-3 py-2">
                  {quickList.map((qa) => (
                    <button
                      key={qa.label}
                      type="button"
                      onClick={() => sendMessage(qa.query)}
                      className="shrink-0 rounded-full border border-[#DDE7D5] bg-[#F5F3E9] px-3 py-1 text-[12px] font-semibold text-[#102C24] transition hover:border-[#174B38] hover:bg-[#DDE7D5]"
                    >
                      {qa.label}
                    </button>
                  ))}
                </div>

                {/* Messages */}
                <div className="flex-1 overflow-y-auto px-3.5 py-3 space-y-3">
                  {messages.map((m) => (
                    <div
                      key={m.id}
                      className={`flex flex-col ${m.role === 'user' ? 'items-end' : 'items-start'}`}
                    >
                      <div
                        className={`max-w-[86%] rounded-2xl px-3.5 py-2.5 text-[14px] leading-relaxed whitespace-pre-line shadow-2xs ${
                          m.role === 'user'
                            ? 'rounded-br-sm bg-[#DDE7D5] text-[#102C24] font-medium'
                            : 'rounded-bl-sm border border-[#DDE7D5] bg-white text-[#202923]'
                        }`}
                      >
                        {m.content}
                      </div>

                      {/* Equipment Results */}
                      {m.results && m.results.length > 0 && (
                        <div className="mt-2 w-full space-y-2">
                          {m.results.map((item) => {
                            const isRental = item.source === 'rental'
                            const isSelectedCompare = compareIds.includes(item.id)
                            return (
                              <div
                                key={`${item.source}-${item.id}`}
                                className="rounded-xl border border-[#DDE7D5] bg-white p-2.5 shadow-2xs transition hover:border-[#174B38]"
                              >
                                <div className="flex items-start gap-2.5">
                                  <div className="h-12 w-12 shrink-0 overflow-hidden rounded-lg border border-[#DDE7D5] bg-[#F5F3E9] flex items-center justify-center">
                                    {item.image_url ? (
                                      <img
                                        src={item.image_url}
                                        alt={item.name}
                                        loading="lazy"
                                        className="h-full w-full object-cover"
                                      />
                                    ) : (
                                      <Tractor className="h-5 w-5 text-[#174B38]" />
                                    )}
                                  </div>
                                  <div className="min-w-0 flex-1">
                                    <div className="flex items-start justify-between gap-2">
                                      <div className="min-w-0">
                                        <div className="truncate text-[13px] font-bold text-[#102C24]">
                                          {item.name}
                                        </div>
                                        <div className="text-[11px] text-[#737D75] truncate">
                                          {item.specs || item.category}
                                        </div>
                                      </div>
                                      {item.price_per_day != null ? (
                                        <span className="shrink-0 text-[12.5px] font-extrabold text-[#174B38]">
                                          {formatINR(item.price_per_day)}
                                          <span className="text-[10px] font-normal text-[#737D75]">/{item.pricing_unit?.replace('per_', '') || 'day'}</span>
                                        </span>
                                      ) : (
                                        <span className="shrink-0 rounded-full bg-[#F5F3E9] px-2 py-0.5 text-[10px] font-semibold text-[#647067]">
                                          Reference
                                        </span>
                                      )}
                                    </div>
                                    <div className="mt-1 flex flex-wrap items-center gap-2 text-[10.5px]">
                                      {item.location && (
                                        <span className="inline-flex items-center gap-1 text-[#737D75]">
                                          <MapPin className="h-3 w-3 text-[#174B38]" />
                                          {item.location}
                                        </span>
                                      )}
                                      {item.match_score != null && (
                                        <span className="rounded-full bg-[#B7E36A] px-2 py-0.5 font-bold text-[#102C24]">
                                          {item.match_score}% Match
                                        </span>
                                      )}
                                      {isRental && item.is_available && (
                                        <span className="inline-flex items-center gap-0.5 font-semibold text-[#174B38]">
                                          <CheckCircle2 className="h-3 w-3" /> Available
                                        </span>
                                      )}
                                    </div>
                                  </div>
                                </div>
                                {item.reason && (
                                  <p className="mt-1.5 text-[11px] text-[#647067] line-clamp-2">
                                    {item.reason}
                                  </p>
                                )}
                                <div className="mt-2 flex flex-wrap items-center gap-1.5">
                                  <Link
                                    to={item.url}
                                    onClick={() => setIsMinimized(true)}
                                    className="inline-flex items-center gap-1 rounded-lg bg-[#102C24] px-2.5 py-1 text-[11px] font-semibold text-[#B7E36A] hover:bg-[#174B38]"
                                  >
                                    View Details
                                  </Link>
                                  {isRental ? (
                                    <>
                                      <button
                                        type="button"
                                        onClick={() => toggleCompareId(item.id)}
                                        className={`rounded-lg border px-2 py-1 text-[11px] font-semibold transition ${
                                          isSelectedCompare
                                            ? 'border-[#174B38] bg-[#DDE7D5] text-[#102C24]'
                                            : 'border-[#DDE7D5] bg-white text-[#174B38] hover:bg-[#F5F3E9]'
                                        }`}
                                      >
                                        {isSelectedCompare ? '✓ Compare' : 'Compare'}
                                      </button>
                                      <Link
                                        to={`/equipment/${item.id}#booking-calendar`}
                                        onClick={() => setIsMinimized(true)}
                                        className="inline-flex items-center gap-1 rounded-lg border border-[#DDE7D5] bg-[#F5F3E9] px-2 py-1 text-[11px] font-semibold text-[#102C24] hover:bg-[#DDE7D5]"
                                      >
                                        <Calendar className="h-3 w-3 text-[#174B38]" />
                                        Check Calendar
                                      </Link>
                                      <button
                                        type="button"
                                        onClick={() => sendMessage(`Calculate rental cost for #${item.id} for 3 days`)}
                                        className="rounded-lg border border-[#DDE7D5] bg-white px-2 py-1 text-[11px] font-semibold text-[#202923] hover:bg-[#F5F3E9]"
                                      >
                                        Calc 3d
                                      </button>
                                    </>
                                  ) : (
                                    <span className="text-[10.5px] font-medium text-[#647067]">
                                      Reference equipment — no live rental listing.
                                    </span>
                                  )}
                                </div>
                              </div>
                            )
                          })}
                        </div>
                      )}

                      {/* Comparison Table */}
                      {m.comparison && m.comparison.length > 0 && (
                        <div className="mt-2 w-full overflow-x-auto rounded-xl border border-[#DDE7D5] bg-white p-2 text-[11px]">
                          <table className="w-full text-left">
                            <thead className="border-b border-[#DDE7D5] text-[#647067]">
                              <tr>
                                <th className="py-1 pr-2">Equipment</th>
                                <th className="py-1 pr-2">Capacity/HP</th>
                                <th className="py-1 pr-2">Rate</th>
                                <th className="py-1">Status</th>
                              </tr>
                            </thead>
                            <tbody className="divide-y divide-[#EFF5EE]">
                              {m.comparison.map((row) => (
                                <tr key={row.id}>
                                  <td className="py-1.5 pr-2 font-semibold text-[#102C24]">{row.name}</td>
                                  <td className="py-1.5 pr-2 text-[#647067]">{row.hp_or_capacity}</td>
                                  <td className="py-1.5 pr-2 font-bold text-[#174B38]">{formatINR(row.price_per_day)}</td>
                                  <td className="py-1.5">{row.available ? 'Available' : 'Unavailable'}</td>
                                </tr>
                              ))}
                            </tbody>
                          </table>
                        </div>
                      )}

                      {/* Follow-up suggestions */}
                      {m.followUps && m.followUps.length > 0 && (
                        <div className="mt-2 flex flex-wrap gap-1.5">
                          {m.followUps.map((sug) => (
                            <button
                              key={sug}
                              type="button"
                              onClick={() => sendMessage(sug)}
                              className="rounded-full border border-[#174B38]/30 bg-white px-2.5 py-1 text-[12px] font-semibold text-[#174B38] transition hover:bg-[#DDE7D5]"
                            >
                              {sug}
                            </button>
                          ))}
                        </div>
                      )}

                      {/* Navigation action links */}
                      {m.actions && m.actions.length > 0 && (
                        <div className="mt-2 flex flex-wrap gap-1.5">
                          {m.actions.map((act) => (
                            <Link
                              key={act.url + act.label}
                              to={act.url}
                              onClick={() => setIsMinimized(true)}
                              className="inline-flex items-center gap-1 rounded-lg bg-[#102C24] px-2.5 py-1 text-[11px] font-semibold text-[#B7E36A] transition hover:bg-[#174B38]"
                            >
                              {act.label}
                              <ArrowRight className="h-3 w-3" />
                            </Link>
                          ))}
                        </div>
                      )}

                      <span className="mt-1 text-[10px] text-[#737D75]">{m.time}</span>
                    </div>
                  ))}

                  {loading && (
                    <div className="flex items-start">
                      <div className="flex items-center gap-1.5 rounded-2xl rounded-bl-sm border border-[#DDE7D5] bg-white px-3.5 py-2.5 text-[12px] text-[#737D75]">
                        <Sparkles className="h-3.5 w-3.5 animate-spin text-[#174B38]" />
                        <span>Thinking...</span>
                      </div>
                    </div>
                  )}
                  <div ref={endRef} />
                </div>

                {compareIds.length >= 2 && (
                  <div className="flex shrink-0 items-center justify-between border-t border-[#DDE7D5] bg-[#DDE7D5]/60 px-3 py-1.5 text-xs">
                    <span className="font-semibold text-[#102C24]">
                      {compareIds.length} listings selected
                    </span>
                    <div className="flex items-center gap-2">
                      <button
                        type="button"
                        onClick={() => {
                          sendMessage(`Compare ${compareIds.map((id) => `#${id}`).join(' ')}`)
                          setCompareIds([])
                        }}
                        className="inline-flex items-center gap-1 rounded-lg bg-[#174B38] px-2.5 py-1 font-semibold text-white hover:bg-[#102C24]"
                      >
                        <Scale className="h-3.5 w-3.5" /> Compare Now
                      </button>
                      <button
                        type="button"
                        onClick={() => setCompareIds([])}
                        className="text-[#647067] hover:text-[#102C24]"
                      >
                        Clear
                      </button>
                    </div>
                  </div>
                )}

                {/* Voice Recording / Notice Banner */}
                {(isListening || voiceNotice) && (
                  <div className="flex shrink-0 items-center justify-between gap-2 border-t border-[#DDE7D5] bg-[#FAFAF6] px-3 py-1.5 text-[11px]">
                    {isListening ? (
                      <>
                        <span className="flex items-center gap-1.5 font-semibold text-red-700">
                          <span className="h-2 w-2 rounded-full bg-red-600 animate-pulse" />
                          Listening ({getSpeechLocale(chatLang)})... Speak now, then review text.
                        </span>
                        <button
                          type="button"
                          onClick={stopVoiceInput}
                          className="rounded-md bg-red-100 px-2 py-0.5 font-bold text-red-700 hover:bg-red-200"
                        >
                          Stop
                        </button>
                      </>
                    ) : (
                      <>
                        <span className="text-[#647067]">{voiceNotice}</span>
                        <button
                          type="button"
                          onClick={() => setVoiceNotice('')}
                          className="font-semibold text-[#174B38] hover:underline"
                        >
                          Dismiss
                        </button>
                      </>
                    )}
                  </div>
                )}

                {/* Input bar */}
                <form
                  onSubmit={(e) => {
                    e.preventDefault()
                    sendMessage(input)
                  }}
                  className="flex shrink-0 items-center gap-1.5 border-t border-[#DDE7D5] bg-white p-2.5"
                >
                  <input
                    ref={fileInputRef}
                    type="file"
                    accept="image/*"
                    onChange={handleImageUpload}
                    className="hidden"
                  />
                  <button
                    type="button"
                    onClick={() => fileInputRef.current?.click()}
                    title="Upload equipment photo"
                    aria-label="Upload equipment photo"
                    className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl border border-[#DDE7D5] bg-[#F5F3E9] text-[#174B38] hover:bg-[#DDE7D5]"
                  >
                    <Camera className="h-4 w-4" />
                  </button>
                  <button
                    type="button"
                    onClick={handleVoiceInput}
                    title={
                      !voiceSupported
                        ? 'Speech input not supported in this browser'
                        : isListening
                          ? 'Stop voice input'
                          : 'Voice input (review before sending)'
                    }
                    aria-label={isListening ? 'Stop voice input' : 'Voice input'}
                    className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-xl border transition ${
                      isListening
                        ? 'border-red-400 bg-red-50 text-red-600'
                        : !voiceSupported
                          ? 'border-[#DDE7D5] bg-[#F5F3E9] text-[#94A39B]'
                          : 'border-[#DDE7D5] bg-[#F5F3E9] text-[#174B38] hover:bg-[#DDE7D5]'
                    }`}
                  >
                    {isListening ? <MicOff className="h-4 w-4" /> : <Mic className="h-4 w-4" />}
                  </button>
                  <input
                    type="text"
                    value={input}
                    onChange={(e) => setInput(e.target.value)}
                    placeholder={PLACEHOLDER_BY_LANG[chatLang] || PLACEHOLDER_BY_LANG.en}
                    aria-label="Message AgriRent Farmer Assistant"
                    className="min-w-0 flex-1 rounded-xl border border-[#DDE7D5] bg-[#F5F3E9] px-3 py-2 text-[14px] text-[#202923] focus:border-[#174B38] focus:bg-white focus:outline-none"
                  />
                  <button
                    type="submit"
                    disabled={loading || !input.trim()}
                    aria-label="Send message"
                    className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-[#B7E36A] text-[#102C24] transition hover:bg-[#C6EC82] disabled:opacity-45"
                  >
                    <Send className="h-4 w-4" />
                  </button>
                </form>
              </>
            )}
          </motion.div>
        )}
      </AnimatePresence>

      {/* Floating Launcher Button */}
      <div className="relative flex items-center justify-end">
        {!isOpen && showTooltip && (
          <div className="mr-3 hidden sm:block rounded-xl bg-[#102C24] px-3 py-1.5 text-[12px] font-semibold text-[#B7E36A] shadow-lg border border-[#B7E36A]/30 whitespace-nowrap">
            Ask Farmer Assistant
          </div>
        )}
        <button
          type="button"
          onClick={() => {
            setIsOpen((v) => !v)
            setIsMinimized(false)
          }}
          onMouseEnter={() => setShowTooltip(true)}
          onMouseLeave={() => setShowTooltip(false)}
          aria-label="Ask Farmer Assistant"
          title="Ask Farmer Assistant"
          className="relative flex h-[58px] w-[58px] items-center justify-center rounded-full border border-[#B7E36A]/50 bg-[#102C24] text-[#B7E36A] shadow-xl transition-transform duration-200 hover:scale-105 hover:bg-[#174B38] focus:outline-none focus:ring-2 focus:ring-[#B7E36A]"
        >
          {!isOpen && (
            <span
              aria-hidden="true"
              className="pointer-events-none absolute inset-0 rounded-full border-2 border-[#B7E36A]/45 animate-ping motion-reduce:animate-none"
            />
          )}
          {isOpen ? <X className="h-6 w-6" /> : <Bot className="h-6 w-6" />}
        </button>
      </div>
    </div>
  )
}
