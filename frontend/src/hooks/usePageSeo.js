import { useEffect } from 'react'

const SITE_URL = 'https://agrirent-ai-by-bhushan-dagwar.vercel.app'
const DEFAULT_IMAGE = `${SITE_URL}/images/hero-india-farm.jpg`

function setMetaTag(attrName, attrValue, content) {
  if (!content) return
  let el = document.head.querySelector(`meta[${attrName}="${attrValue}"]`)
  if (!el) {
    el = document.createElement('meta')
    el.setAttribute(attrName, attrValue)
    document.head.appendChild(el)
  }
  el.setAttribute('content', content)
}

function setCanonical(href) {
  let el = document.head.querySelector('link[rel="canonical"]')
  if (!el) {
    el = document.createElement('link')
    el.setAttribute('rel', 'canonical')
    document.head.appendChild(el)
  }
  el.setAttribute('href', href)
}

/**
 * Lightweight zero-dependency SEO hook for per-route title, description,
 * canonical URL, robots directive, Open Graph, and Twitter Card tags.
 */
export function usePageSeo({
  title,
  description,
  path = '/',
  robots = 'index, follow',
  image = DEFAULT_IMAGE,
}) {
  useEffect(() => {
    const cleanPath = path.startsWith('/') ? path : `/${path}`
    const canonicalUrl = `${SITE_URL}${cleanPath}`

    if (title) {
      document.title = title
      setMetaTag('property', 'og:title', title)
      setMetaTag('name', 'twitter:title', title)
    }
    if (description) {
      setMetaTag('name', 'description', description)
      setMetaTag('property', 'og:description', description)
      setMetaTag('name', 'twitter:description', description)
    }
    setMetaTag('name', 'robots', robots)
    setMetaTag('property', 'og:url', canonicalUrl)
    setMetaTag('property', 'og:image', image)
    setMetaTag('name', 'twitter:image', image)
    setCanonical(canonicalUrl)
  }, [title, description, path, robots, image])
}
