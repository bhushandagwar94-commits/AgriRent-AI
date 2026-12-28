# AgriRent AI — Progressive Web App (PWA) Guide

AgriRent AI is a lightweight, installable **Progressive Web Application (PWA)** built with React, Vite, and `vite-plugin-pwa`.

---

## 1. PWA Configuration Summary
- **Manifest:** `AgriRent AI` (`short_name: AgriRent`), `display: standalone`, `theme_color: #102C24`, `background_color: #F5F3E9`, `start_url: /`, `scope: /`.
- **Icons:** `pwa-192x192.png`, `pwa-512x512.png`, `pwa-maskable-512x512.png`, `apple-touch-icon-180x180.png`, `favicon-32x32.png` in `frontend/public/icons/`.
- **Service Worker (`registerType: 'prompt'`):**
  - Precaches static app shell assets (`js`, `css`, `html`, `ico`, `png`, `jpg`, `webp`, `svg`, `woff2`).
  - Caches `india_states.geojson` and `/images/*` with `CacheFirst`.
  - Enforces **`NetworkOnly`** for **all** `/api/*` and `/uploads/*` requests — authentication tokens, private farmer/owner/admin data, and booking transactions are never cached.
  - Provides [`frontend/public/offline.html`](../frontend/public/offline.html) with a live connectivity check.

---

## 2. Installing AgriRent AI

### Desktop (Chrome / Edge)
1. Open the HTTPS deployment URL in Chrome or Edge.
2. Click the **Install** button in the bottom prompt (or the install icon in the browser address bar).

### Android (Chrome)
1. Open the HTTPS deployment URL in Chrome on Android.
2. Tap **Install** on the in-app prompt, or open **⋮ Menu → Add to Home screen / Install app**.

### iOS (Safari)
1. Open the HTTPS deployment URL in Safari.
2. Tap the **Share** button → **Add to Home Screen**.

---

## 3. Running & Testing Locally
```powershell
cd frontend
npm run build
npm run preview
```
Note: Service workers and PWA installation require **HTTPS** in production (or `http://localhost` for local testing).
