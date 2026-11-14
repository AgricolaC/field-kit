---
name: pwa-development
description: Build installable, offline-first Progressive Web Apps with Service Workers and Web Manifests.
---

# Progressive Web App (PWA) Development

Build installable, offline-first Progressive Web Applications with robust Service Worker caching, Web App Manifests, and native-like standalone behavior.

## Core PWA Architecture

Every production PWA requires three foundational artifacts:
1. **Web App Manifest (`manifest.json`)**: Declares app metadata, display mode, orientation, and icons.
2. **Service Worker (`sw.js`)**: Manages offline asset caching and network intercept strategies.
3. **Registration Script**: Safely registers the Service Worker on window load without blocking render.

## 1. Web App Manifest (`manifest.json`)

```json
{
  "name": "Chromatic TR",
  "short_name": "Chromatic",
  "description": "Renkli Müzik Teorisi Laboratuvarı",
  "start_url": "/",
  "display": "standalone",
  "background_color": "#09090d",
  "theme_color": "#09090d",
  "orientation": "portrait-primary",
  "icons": [
    {
      "src": "/icons/icon-192.png",
      "sizes": "192x192",
      "type": "image/png",
      "purpose": "any maskable"
    },
    {
      "src": "/icons/icon-512.png",
      "sizes": "512x512",
      "type": "image/png",
      "purpose": "any maskable"
    }
  ]
}
```

## 2. Offline-First Service Worker Strategy

Use **Cache-First (Stale-While-Revalidate)** for core app assets (HTML, CSS, JS, fonts, audio) to guarantee instant offline load:

```javascript
const CACHE_NAME = 'app-v1.0.0';
const STATIC_ASSETS = [
  '/',
  '/index.html',
  '/manifest.json',
  '/css/style.css',
  '/js/app.js'
];

// Install: pre-cache static shell
self.addEventListener('install', event => {
  event.waitUntil(
    caches.open(CACHE_NAME).then(cache => cache.addAll(STATIC_ASSETS))
  );
  self.skipWaiting();
});

// Activate: clean up stale caches
self.addEventListener('activate', event => {
  event.waitUntil(
    caches.keys().then(keys => Promise.all(
      keys.filter(k => k !== CACHE_NAME).map(k => caches.delete(k))
    ))
  );
  self.clients.claim();
});

// Fetch: Cache-first with network fallback
self.addEventListener('fetch', event => {
  if (event.request.method !== 'GET') return;
  event.respondWith(
    caches.match(event.request).then(cached => {
      return cached || fetch(event.request).then(response => {
        if (!response || response.status !== 200 || response.type !== 'basic') {
          return response;
        }
        const toCache = response.clone();
        caches.open(CACHE_NAME).then(cache => cache.put(event.request, toCache));
        return response;
      });
    }).catch(() => caches.match('/offline.html'))
  );
});
```

## 3. Install Prompt Handling (`beforeinstallprompt`)

Capture the native browser install event and provide an in-app trigger:

```javascript
let deferredPrompt;
window.addEventListener('beforeinstallprompt', e => {
  e.preventDefault();
  deferredPrompt = e;
  const installBtn = document.getElementById('pwaInstallBtn');
  if (installBtn) {
    installBtn.style.display = 'block';
    installBtn.addEventListener('click', async () => {
      deferredPrompt.prompt();
      const { outcome } = await deferredPrompt.userChoice;
      if (outcome === 'accepted') installBtn.style.display = 'none';
      deferredPrompt = null;
    });
  }
});
```

## Verification Checklist

- [ ] `manifest.json` linked in `<head>` with `theme-color` and `apple-mobile-web-app-capable`.
- [ ] Service worker registers without console errors.
- [ ] App launches and works 100% offline in Airplane mode.
- [ ] Lighthouse PWA audit passes with zero critical errors.
