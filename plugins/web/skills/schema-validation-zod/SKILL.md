---
name: schema-validation-zod
description: Enforce runtime schema validation for storage, network payloads, and inputs using Zod.
---

# Runtime Schema Validation & Data Contracts

Enforce type-safe runtime boundaries for LocalStorage, IndexedDB, network responses, and user inputs using Zod schemas.

## 1. Validating Client Storage Schemas

Never trust data stored in `localStorage` or `IndexedDB` across app updates. Parse with fallback:

```typescript
import { z } from 'zod';

export const UserProgressSchema = z.object({
  schemaVersion: z.literal(1).default(1),
  xp: z.number().nonnegative().default(0),
  streak: z.number().int().nonnegative().default(1),
  lastActiveDate: z.string().datetime().default(() => new Date().toISOString()),
  unlockedRooms: z.array(z.number().int().min(1).max(7)).default([1]),
  blindMode: z.boolean().default(false),
  customProgression: z.array(
    z.object({
      root: z.number().min(0).max(11),
      quality: z.enum(['maj', 'min', 'dim', 'aug', '7', 'maj7', 'm7'])
    })
  ).default([])
});

export type UserProgress = z.infer<typeof UserProgressSchema>;

export function loadSafeUserProgress(rawStorageString: string | null): UserProgress {
  if (!rawStorageString) {
    return UserProgressSchema.parse({});
  }

  try {
    const rawJson = JSON.parse(rawStorageString);
    const parsed = UserProgressSchema.safeParse(rawJson);
    if (parsed.success) {
      return parsed.data;
    }
    console.warn('Storage schema mismatch, resetting to defaults:', parsed.error.format());
    return UserProgressSchema.parse({});
  } catch {
    return UserProgressSchema.parse({});
  }
}
```

## 2. API Response Validation Contracts

```typescript
export const ApiChordDetectionResultSchema = z.object({
  chordName: z.string(),
  rootPitchClass: z.number().min(0).max(11),
  intervals: z.array(z.number()),
  feelingTurkish: z.string(),
  isConsonant: z.boolean()
});

export async function fetchChordAnalysis(notes: number[]) {
  const res = await fetch('/api/chord-detect', {
    method: 'POST',
    body: JSON.stringify({ notes })
  });
  const data = await res.json();
  // Guaranteed type safety at runtime
  return ApiChordDetectionResultSchema.parse(data);
}
```

## 3. Storage Version Migration Pattern

```typescript
export function migrateStorageData(rawJson: Record<string, unknown>): UserProgress {
  const version = rawJson.schemaVersion || 0;

  if (version === 0) {
    // Migration from v0 to v1
    rawJson.schemaVersion = 1;
    rawJson.unlockedRooms = [1];
  }

  return UserProgressSchema.parse(rawJson);
}
```
