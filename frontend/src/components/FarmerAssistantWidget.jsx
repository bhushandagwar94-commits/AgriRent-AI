import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { AnimatePresence, motion } from 'framer-motion'
import {
  Bot,
  ChevronUp,
  Minus,
  Send,
  Sparkles,
  Trash2,
  X,
  ArrowRight,
  MapPin,
  CheckCircle2,
} from 'lucide-react'
import api from '../services/api'
import { useLanguage } from '../context/LanguageContext'
import { formatINR } from '../utils/formatters'

const WELCOME_BY_LANG = {
  en: 'Namaste! Welcome to AgriRent AI. How can I help you with your farming equipment needs today?',
  hi: 'नमस्ते! AgriRent AI में आपका स्वागत है। आज मैं आपकी खेती के उपकरण की जरूरतों में कैसे मदद कर सकता हूँ?',
  mr: 'नमस्कार! AgriRent AI मध्ये तुमचे स्वागत आहे. आज मी तुमच्या शेतीच्या अवजारांच्या गरजांसाठी कशी मदत करू शकतो?',
}

const QUICK_ACTIONS = {
  en: [
    { label: 'Find Agricultural Equipment', query: 'Find agricultural equipment' },
    { label: 'Recommend Equipment', query: 'Recommend equipment for Cotton 3 acres' },
    { label: 'Check Rental Prices', query: 'Check rental prices for tractor and rotavator' },
    { label: 'Find Water Pumps', query: 'I need a water pump' },
    { label: 'Find Sprayers', query: 'Find sprayers' },
    { label: 'Help with Booking', query: 'How to book equipment?' },
  ],
  hi: [
    { label: 'कृषि उपकरण खोजें', query: 'कृषि उपकरण खोजें' },
    { label: 'उपकरण सुझाव', query: 'कपास 3 एकड़ के लिए उपकरण सुझाव दें' },
    { label: 'किराया दरें देखें', query: 'ट्रैक्टर और रोटावेटर का किराया भाव बताएं' },
    { label: 'पानी का पंप खोजें', query: 'मुझे पानी का पंप चाहिए' },
    { label: 'स्प्रेयर खोजें', query: 'स्प्रेयर दिखाएं' },
    { label: 'बुकिंग सहायता', query: 'उपकरण कैसे बुक करें?' },
  ],
  mr: [
    { label: 'शेती अवजारे शोधा', query: 'शेती अवजारे शोधा' },
    { label: 'अवजार शिफारस', query: 'कापूस 3 एकरसाठी अवजारे शिफारस करा' },
    { label: 'भाडे दर पहा', query: 'ट्रॅक्टर आणि रोटाव्हेटरचा भाडे दर सांगा' },
    { label: 'पाण्याचा पंप शोधा', query: 'मला पाण्याचा पंप हवा आहे' },
    { label: 'फवारणी यंत्र शोधा', query: 'फवारणी यंत्र दाखवा' },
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
  const [showTooltip, setShowTooltip] = useState(false)
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [context, setContext] = useState({})
  const [messages, setMessages] = useState([
    {
      id: 'welcome',
      role: 'assistant',
      content: WELCOME_BY_LANG[appLang] || WELCOME_BY_LANG.en,
      time: nowTime(),
      results: [],
      actions: [],
      followUps: [],
    },
  ])

  const endRef = useRef(null)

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
    setMessages([
      {
        id: `welcome-${Date.now()}`,
        role: 'assistant',
        content: WELCOME_BY_LANG[chatLang] || WELCOME_BY_LANG.en,
        time: nowTime(),
        results: [],
        actions: [],
        followUps: [],
      },
    ])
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
      setMessages((prev) => [
        ...prev,
        {
          id: `a-${Date.now()}`,
          role: 'assistant',
          content: data.reply,
          time: nowTime(),
          results: data.results || [],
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
    <div className="fixed bottom-4 right-4 z-50 sm:bottom-6 sm:right-6">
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
                ? 'w-[calc(100vw-24px)] sm:w-[390px] h-auto'
                : 'w-[calc(100vw-24px)] sm:w-[390px] h-[70vh] max-h-[600px] sm:h-[540px]'
            }`}
          >
            {/* Header */}
            <div
              onClick={() => {
                if (isMinimized) setIsMinimized(false)
              }}
              className={`flex shrink-0 items-center justify-between gap-2 bg-[#102C24] px-3.5 py-3 text-white ${
                isMinimized ? 'cursor-pointer hover:bg-[#14392e]' : ''
              }`}
            >
              <div className="flex items-center gap-2.5 min-w-0">
                <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl border border-[#B7E36A]/40 bg-[#174B38] text-[#B7E36A]">
                  <Bot className="h-4.5 w-4.5" />
                </span>
                <div className="min-w-0">
                  <div className="text-[13.5px] font-bold leading-tight text-white whitespace-nowrap">
                    AgriRent Farmer Assistant
                  </div>
                  <div className="flex items-center gap-1.5 text-[11px] text-[#B7E36A]">
                    <span className="h-1.5 w-1.5 rounded-full bg-[#B7E36A]" />
                    {isMinimized ? 'Click to expand' : 'Online • EN / हिं / म'}
                  </div>
                </div>
              </div>

              <div
                className="flex shrink-0 items-center gap-1"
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
                      className="rounded-lg p-1.5 text-[#DDE7D5] transition hover:bg-white/10 hover:text-white"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </>
                )}
                <button
                  type="button"
                  onClick={() => setIsMinimized((v) => !v)}
                  title={isMinimized ? 'Expand chat' : 'Minimize chat'}
                  aria-label={isMinimized ? 'Expand chat' : 'Minimize chat'}
                  className="rounded-lg p-1.5 text-[#DDE7D5] transition hover:bg-white/10 hover:text-white"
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
                          {m.results.map((item) => (
                            <Link
                              key={`${item.source}-${item.id}`}
                              to={item.url}
                              onClick={() => setIsMinimized(true)}
                              className="block rounded-xl border border-[#DDE7D5] bg-white p-2.5 shadow-2xs transition hover:border-[#174B38]"
                            >
                              <div className="flex items-start justify-between gap-2">
                                <div className="min-w-0">
                                  <div className="truncate text-[13px] font-bold text-[#102C24]">
                                    {item.name}
                                  </div>
                                  <div className="text-[11px] text-[#737D75]">
                                    {item.category}
                                    {item.source === 'catalog' ? ' • Catalogue' : ''}
                                  </div>
                                </div>
                                {item.price_per_day != null && (
                                  <span className="shrink-0 text-[13px] font-extrabold text-[#174B38]">
                                    {formatINR(item.price_per_day)}
                                  </span>
                                )}
                              </div>
                              <div className="mt-1.5 flex flex-wrap items-center justify-between gap-2 text-[11px]">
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
                                {item.is_available && (
                                  <span className="inline-flex items-center gap-0.5 font-semibold text-[#174B38]">
                                    <CheckCircle2 className="h-3 w-3" /> Available
                                  </span>
                                )}
                              </div>
                              {item.reason && (
                                <p className="mt-1 text-[11px] text-[#737D75] line-clamp-1">
                                  {item.reason}
                                </p>
                              )}
                            </Link>
                          ))}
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

                {/* Input bar */}
                <form
                  onSubmit={(e) => {
                    e.preventDefault()
                    sendMessage(input)
                  }}
                  className="flex shrink-0 items-center gap-2 border-t border-[#DDE7D5] bg-white p-2.5"
                >
                  <input
                    type="text"
                    value={input}
                    onChange={(e) => setInput(e.target.value)}
                    placeholder={PLACEHOLDER_BY_LANG[chatLang] || PLACEHOLDER_BY_LANG.en}
                    aria-label="Message AgriRent Farmer Assistant"
                    className="flex-1 rounded-xl border border-[#DDE7D5] bg-[#F5F3E9] px-3 py-2 text-[14px] text-[#202923] focus:border-[#174B38] focus:bg-white focus:outline-none"
                  />
                  <button
                    type="submit"
                    disabled={loading || !input.trim()}
                    aria-label="Send message"
                    className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-[#B7E36A] text-[#102C24] transition hover:bg-[#C6EC82] disabled:opacity-45"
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
