import { useCallback, useEffect, useState } from 'react'
import { AlertTriangle, Download, RefreshCw, WifiOff, X } from 'lucide-react'
import { useRegisterSW } from 'virtual:pwa-register/react'
import { API_BASE_URL } from '../services/api'

const INSTALL_DISMISSED_KEY = 'agrirent_install_dismissed'

export default function PwaStatusBar() {
  const [isOffline, setIsOffline] = useState(
    typeof navigator !== 'undefined' ? !navigator.onLine : false
  )
  const [backendUnavailable, setBackendUnavailable] = useState(false)
  const [checking, setChecking] = useState(false)
  const [retryFeedback, setRetryFeedback] = useState('')
  const [installPrompt, setInstallPrompt] = useState(null)
  const [dismissInstall, setDismissInstall] = useState(() => {
    try {
      return sessionStorage.getItem(INSTALL_DISMISSED_KEY) === '1'
    } catch {
      return false
    }
  })

  const {
    needRefresh: [needRefresh, setNeedRefresh],
    updateServiceWorker,
  } = useRegisterSW({
    onRegisterError(err) {
      console.debug('SW registration note:', err)
    },
  })

  const checkConnectivity = useCallback(async (manual = false) => {
    if (manual) {
      setChecking(true)
      setRetryFeedback('')
    }

    if (typeof navigator !== 'undefined' && !navigator.onLine) {
      setIsOffline(true)
      setBackendUnavailable(false)
      if (manual) {
        setRetryFeedback('Device internet is disconnected. Please check Wi-Fi or mobile data.')
        setChecking(false)
      }
      return false
    }

    setIsOffline(false)
    try {
      const res = await fetch(`${API_BASE_URL}/api/health`, { cache: 'no-store' })
      if (res.ok) {
        setBackendUnavailable(false)
        setRetryFeedback('')
        if (manual) setChecking(false)
        return true
      }
      throw new Error(`Health status ${res.status}`)
    } catch {
      setBackendUnavailable(true)
      if (manual) {
        setRetryFeedback('Still unable to reach AgriRent AI server. Please try again shortly.')
      }
      return false
    } finally {
      if (manual) setChecking(false)
    }
  }, [])

  useEffect(() => {
    const goOffline = () => {
      setIsOffline(true)
      setBackendUnavailable(false)
    }
    const goOnline = () => {
      setIsOffline(false)
      checkConnectivity(false)
    }
    const onBackendOk = () => {
      setIsOffline(false)
      setBackendUnavailable(false)
      setRetryFeedback('')
    }
    const onNetworkIssue = () => {
      checkConnectivity(false)
    }

    window.addEventListener('offline', goOffline)
    window.addEventListener('online', goOnline)
    window.addEventListener('agrirent:backend-ok', onBackendOk)
    window.addEventListener('agrirent:network-issue', onNetworkIssue)

    const onBeforeInstall = (e) => {
      e.preventDefault()
      setInstallPrompt(e)
    }
    window.addEventListener('beforeinstallprompt', onBeforeInstall)

    return () => {
      window.removeEventListener('offline', goOffline)
      window.removeEventListener('online', goOnline)
      window.removeEventListener('agrirent:backend-ok', onBackendOk)
      window.removeEventListener('agrirent:network-issue', onNetworkIssue)
      window.removeEventListener('beforeinstallprompt', onBeforeInstall)
    }
  }, [checkConnectivity])

  useEffect(() => {
    if (!backendUnavailable || isOffline) return undefined
    const timer = setInterval(() => {
      checkConnectivity(false)
    }, 10000)
    return () => clearInterval(timer)
  }, [backendUnavailable, isOffline, checkConnectivity])

  const handleInstall = async () => {
    if (!installPrompt) return
    installPrompt.prompt()
    try {
      await installPrompt.userChoice
    } finally {
      setInstallPrompt(null)
    }
  }

  const handleDismissInstall = () => {
    setDismissInstall(true)
    try {
      sessionStorage.setItem(INSTALL_DISMISSED_KEY, '1')
    } catch {
      // ignore storage errors
    }
  }

  return (
    <>
      {/* Case A: Device Internet Disconnected */}
      {isOffline && (
        <div
          role="status"
          className="sticky top-0 z-50 flex flex-wrap items-center justify-center gap-2 bg-amber-950 px-4 py-2 text-center text-xs font-medium text-amber-100"
        >
          <WifiOff className="h-3.5 w-3.5 shrink-0 text-[#B7E36A]" />
          <span>
            You are offline. Cached pages remain viewable, while live bookings, login, and AI recommendations require internet.
          </span>
          <button
            type="button"
            onClick={() => checkConnectivity(true)}
            disabled={checking}
            className="rounded-lg bg-[#B7E36A] px-2.5 py-0.5 text-[11px] font-bold text-[#102C24] hover:bg-[#C6EC82] disabled:opacity-60"
          >
            {checking ? 'Checking...' : 'Try Again'}
          </button>
        </div>
      )}

      {/* Case B: Internet Available, Backend Server Unreachable */}
      {!isOffline && backendUnavailable && (
        <div
          role="alert"
          className="sticky top-0 z-50 flex flex-wrap items-center justify-center gap-2.5 border-b border-red-200 bg-red-50 px-4 py-2.5 text-center text-xs text-red-900"
        >
          <AlertTriangle className="h-4 w-4 shrink-0 text-red-700" />
          <div className="text-left sm:text-center">
            <strong className="font-bold">Unable to connect to AgriRent AI services.</strong>{' '}
            <span>
              Your internet connection appears to be working, but our application server is currently unreachable. Please try again.
            </span>
            {retryFeedback && (
              <span className="ml-2 font-semibold text-red-800">{retryFeedback}</span>
            )}
          </div>
          <button
            type="button"
            onClick={() => checkConnectivity(true)}
            disabled={checking}
            className="inline-flex items-center gap-1 rounded-lg bg-[#102C24] px-3 py-1 text-[11px] font-bold text-[#B7E36A] hover:bg-[#174B38] disabled:opacity-60"
          >
            <RefreshCw className={`h-3 w-3 ${checking ? 'animate-spin' : ''}`} />
            {checking ? 'Checking...' : 'Try Again'}
          </button>
        </div>
      )}

      {/* New Version Available Banner */}
      {needRefresh && (
        <div
          role="alert"
          className="fixed top-16 right-4 z-50 flex items-center gap-3 rounded-2xl border border-[#B7E36A] bg-[#102C24] px-4 py-2.5 text-xs text-white shadow-xl"
        >
          <span className="font-semibold">New AgriRent AI version available.</span>
          <button
            type="button"
            onClick={() => updateServiceWorker(true)}
            className="inline-flex items-center gap-1 rounded-lg bg-[#B7E36A] px-2.5 py-1 font-bold text-[#102C24] hover:bg-[#C6EC82]"
          >
            <RefreshCw className="h-3 w-3" /> Update
          </button>
          <button
            type="button"
            onClick={() => setNeedRefresh(false)}
            aria-label="Dismiss update notification"
            className="text-[#DDE7D5] hover:text-white"
          >
            <X className="h-3.5 w-3.5" />
          </button>
        </div>
      )}

      {/* Install PWA Prompt Banner */}
      {installPrompt && !dismissInstall && (
        <div className="fixed bottom-20 left-3 right-20 z-40 mx-auto flex max-w-md items-center justify-between gap-2 rounded-2xl border border-[#B7E36A]/50 bg-[#102C24] px-3.5 py-2.5 text-white shadow-2xl md:bottom-5 md:left-5 md:right-auto md:px-4 md:py-3">
          <div className="min-w-0">
            <div className="text-xs font-extrabold text-[#B7E36A]">Install AgriRent AI</div>
            <div className="truncate text-[11px] text-[#DDE7D5]">
              Add to your home screen for quick field access.
            </div>
          </div>
          <div className="flex shrink-0 items-center gap-2">
            <button
              type="button"
              onClick={handleInstall}
              className="inline-flex items-center gap-1 rounded-xl bg-[#B7E36A] px-3 py-1.5 text-xs font-bold text-[#102C24] hover:bg-[#C6EC82]"
            >
              <Download className="h-3.5 w-3.5" /> Install
            </button>
            <button
              type="button"
              onClick={handleDismissInstall}
              aria-label="Dismiss install prompt"
              className="rounded-lg p-1 text-[#DDE7D5] hover:bg-white/10"
            >
              <X className="h-4 w-4" />
            </button>
          </div>
        </div>
      )}
    </>
  )
}
