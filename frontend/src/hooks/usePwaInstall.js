import { useCallback, useEffect, useState } from 'react'

const INSTALL_GUIDE_EVENT = 'agrirent:open-install-guide'
const INSTALL_CHANGE_EVENT = 'agrirent:pwa-install-change'

function detectStandalone() {
  if (typeof window === 'undefined') return false
  return (
    window.matchMedia?.('(display-mode: standalone)')?.matches === true ||
    window.navigator?.standalone === true ||
    Boolean(window.__agrirentAppInstalled)
  )
}

function detectIos() {
  if (typeof navigator === 'undefined') return false
  const ua = navigator.userAgent || ''
  const isAppleMobile = /iPhone|iPad|iPod/i.test(ua)
  const isIpadOs = navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1
  return isAppleMobile || isIpadOs
}

/**
 * Shared PWA installation hook.
 * Reads the early-captured `window.__agrirentInstallPrompt` so fast
 * `beforeinstallprompt` events before React mount are never lost.
 */
export function usePwaInstall() {
  const [deferredPrompt, setDeferredPrompt] = useState(() =>
    typeof window !== 'undefined' ? window.__agrirentInstallPrompt || null : null
  )
  const [isInstalled, setIsInstalled] = useState(() => detectStandalone())
  const [showGuide, setShowGuide] = useState(false)
  const isIos = detectIos()

  useEffect(() => {
    const syncState = () => {
      setDeferredPrompt(window.__agrirentInstallPrompt || null)
      setIsInstalled(detectStandalone())
    }

    const onBeforeInstall = (e) => {
      e.preventDefault()
      window.__agrirentInstallPrompt = e
      setDeferredPrompt(e)
    }

    const onAppInstalled = () => {
      window.__agrirentAppInstalled = true
      window.__agrirentInstallPrompt = null
      setDeferredPrompt(null)
      setIsInstalled(true)
      setShowGuide(false)
    }

    const onOpenGuide = () => setShowGuide(true)

    const mediaQuery = window.matchMedia?.('(display-mode: standalone)')
    const onDisplayModeChange = () => setIsInstalled(detectStandalone())

    syncState()
    window.addEventListener('beforeinstallprompt', onBeforeInstall)
    window.addEventListener('appinstalled', onAppInstalled)
    window.addEventListener(INSTALL_CHANGE_EVENT, syncState)
    window.addEventListener(INSTALL_GUIDE_EVENT, onOpenGuide)
    mediaQuery?.addEventListener?.('change', onDisplayModeChange)

    return () => {
      window.removeEventListener('beforeinstallprompt', onBeforeInstall)
      window.removeEventListener('appinstalled', onAppInstalled)
      window.removeEventListener(INSTALL_CHANGE_EVENT, syncState)
      window.removeEventListener(INSTALL_GUIDE_EVENT, onOpenGuide)
      mediaQuery?.removeEventListener?.('change', onDisplayModeChange)
    }
  }, [])

  const triggerInstall = useCallback(async () => {
    if (isInstalled) return
    const promptEvent = deferredPrompt || window.__agrirentInstallPrompt
    if (promptEvent) {
      promptEvent.prompt()
      try {
        const choice = await promptEvent.userChoice
        if (choice?.outcome === 'accepted') {
          window.__agrirentInstallPrompt = null
          setDeferredPrompt(null)
        }
      } catch {
        // ignore userChoice error
      }
      return
    }
    // Fallback for iOS Safari or browsers where native prompt is unavailable
    window.dispatchEvent(new CustomEvent(INSTALL_GUIDE_EVENT))
  }, [deferredPrompt, isInstalled])

  return {
    canNativeInstall: Boolean(deferredPrompt),
    isInstalled,
    isIos,
    showGuide,
    setShowGuide,
    triggerInstall,
  }
}
