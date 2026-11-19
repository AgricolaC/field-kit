---
name: tauri-v2
description: Build cross-platform desktop and mobile apps with web frontends and Rust backends.
---

# Tauri v2 Hybrid Desktop & Mobile Engineering

Build ultra-lightweight, secure cross-platform desktop (macOS, Windows, Linux) and mobile (iOS, Android) applications using web frontends and Rust.

## Project Setup

```bash
# Initialize Tauri v2 in an existing frontend
npx @tauri-apps/cli init
```

### `src-tauri/tauri.conf.json` Core Structure

```json
{
  "productName": "Chromatic TR",
  "version": "1.0.0",
  "identifier": "com.chromatic.desktop",
  "build": {
    "frontendDist": "../dist",
    "devUrl": "http://localhost:5173"
  },
  "app": {
    "windows": [
      {
        "title": "Chromatic TR",
        "width": 480,
        "height": 840,
        "resizable": true,
        "fullscreen": false
      }
    ],
    "security": {
      "csp": "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' asset: https://asset.localhost data:; connect-src ipc: http://ipc.localhost"
    }
  },
  "bundle": {
    "active": true,
    "targets": "all",
    "icon": [
      "icons/32x32.png",
      "icons/128x128.png",
      "icons/icon.icns",
      "icons/icon.ico"
    ]
  }
}
```

## Frontend-to-Rust IPC Commands

Define type-safe commands in `src-tauri/src/lib.rs`:

```rust
#[tauri::command]
fn get_audio_driver_status() -> Result<String, String> {
    Ok("Native low-latency audio active".into())
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    tauri::Builder::default()
        .invoke_handler(tauri::generate_handler![get_audio_driver_status])
        .run(tauri::generate_context!())
        .expect("error while running tauri application");
}
```

Invoke from JavaScript / TypeScript:

```javascript
import { invoke } from '@tauri-apps/api/core';

const status = await invoke('get_audio_driver_status');
console.log(status);
```

## Cross-Platform Build Commands

- **Desktop Development**: `npx tauri dev`
- **Desktop Production Bundle**: `npx tauri build`
- **Mobile Development (iOS/Android)**: `npx tauri ios dev` / `npx tauri android dev`
