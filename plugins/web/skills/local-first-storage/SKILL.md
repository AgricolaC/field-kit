---
name: local-first-storage
description: Implement offline-first client storage and reactive state sync with IndexedDB and LocalStorage.
---

# Local-First Storage & Client State Persistence

Build resilient, offline-first client storage layers that persist user state, game progress, preferences, and offline queues without backend round-trip dependencies.

## Storage Hierarchy & Decision Matrix

1. **LocalStorage**: Fast, synchronous key-value store for simple settings (theme, sound volume, current level index, blind mode toggle). Limit to $<5\text{MB}$.
2. **IndexedDB**: Asynchronous object store for large datasets (custom song progressions, audio caches, level completion history, offline sync queues).
3. **Reactive In-Memory Store**: Synchronous in-memory state (Zustand, Nano Stores, or custom EventEmitter) backed by automatic async storage flush.

## 1. Zero-Dependency Reactive Store Pattern

```javascript
class Store {
  constructor(key, initialData) {
    this.key = key;
    this.data = this.load(initialData);
    this.listeners = new Set();
  }

  load(fallback) {
    try {
      const item = localStorage.getItem(this.key);
      return item ? JSON.parse(item) : fallback;
    } catch {
      return fallback;
    }
  }

  save() {
    try {
      localStorage.setItem(this.key, JSON.stringify(this.data));
    } catch (e) {
      console.warn('Storage quota exceeded:', e);
    }
    this.listeners.forEach(fn => fn(this.data));
  }

  get state() {
    return this.data;
  }

  update(fn) {
    this.data = fn(this.data);
    this.save();
  }

  subscribe(listener) {
    this.listeners.add(listener);
    return () => this.listeners.delete(listener);
  }
}

// Usage for user progression
const userStore = new Store('chromatic_user_state', {
  xp: 0,
  streak: 1,
  unlockedRooms: [1],
  blindMode: false,
  customChords: []
});
```

## 2. IndexedDB Helper for Structured Offline Data

```javascript
class IDBStore {
  constructor(dbName = 'AppDB', storeName = 'offline_data', version = 1) {
    this.dbName = dbName;
    this.storeName = storeName;
    this.version = version;
    this.db = null;
  }

  async open() {
    if (this.db) return this.db;
    return new Promise((resolve, reject) => {
      const req = indexedDB.open(this.dbName, this.version);
      req.onupgradeneeded = (e) => {
        const db = e.target.result;
        if (!db.objectStoreNames.contains(this.storeName)) {
          db.createObjectStore(this.storeName, { keyPath: 'id' });
        }
      };
      req.onsuccess = (e) => {
        this.db = e.target.result;
        resolve(this.db);
      };
      req.onerror = (e) => reject(e.target.error);
    });
  }

  async put(item) {
    const db = await this.open();
    return new Promise((resolve, reject) => {
      const tx = db.transaction(this.storeName, 'readwrite');
      tx.objectStore(this.storeName).put(item);
      tx.oncomplete = () => resolve();
      tx.onerror = () => reject(tx.error);
    });
  }

  async getAll() {
    const db = await this.open();
    return new Promise((resolve, reject) => {
      const tx = db.transaction(this.storeName, 'readonly');
      const req = tx.objectStore(this.storeName).getAll();
      req.onsuccess = () => resolve(req.result);
      req.onerror = () => reject(req.error);
    });
  }
}
```

## Verification Checklist

- [ ] State persists across full browser refreshes and tab closures.
- [ ] Quota errors (`QuotaExceededError`) are caught and handled gracefully.
- [ ] Corrupted JSON in localStorage falls back to initial schema without crashing.
