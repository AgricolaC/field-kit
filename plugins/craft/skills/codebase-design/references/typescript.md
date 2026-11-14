# TypeScript Architecture & Type-Level Rigor

Build deep, type-safe application architectures using discriminated unions, exhaustive pattern matching, and branded domain primitives at module seams.

## 1. Discriminated Unions Over Boolean Soup

Never represent complex UI or domain states with multiple independent booleans (`isLoading`, `hasError`, `isPlaying`, `isQuizActive`). Model state transitions as a single discriminated union:

```typescript
export type AsyncState<TData, TError = string> =
  | { status: 'idle' }
  | { status: 'loading' }
  | { status: 'success'; data: TData }
  | { status: 'error'; error: TError };

export type QuizFlowState =
  | { stage: 'prompting'; rootNote: MidiNote; targetInterval: IntervalName }
  | { stage: 'playing_audio'; startedAt: number }
  | { stage: 'awaiting_answer'; options: IntervalName[] }
  | { stage: 'verdict'; chosen: IntervalName; isCorrect: boolean; streak: number }
  | { stage: 'level_complete'; totalXp: number; unlockedRooms: string[] };
```

### Exhaustive Matching with `assertNever`

Guarantee at compile-time that every state branch is handled:

```typescript
export function assertNever(x: never): never {
  throw new Error(`Unhandled discriminated union case: ${JSON.stringify(x)}`);
}

export function renderQuizStatus(state: QuizFlowState): string {
  switch (state.stage) {
    case 'prompting': return 'Dinleyin...';
    case 'playing_audio': return 'Ses çalınıyor...';
    case 'awaiting_answer': return 'Doğru aralığı seçin';
    case 'verdict': return state.isCorrect ? 'Tebrikler!' : 'Tekrar deneyin';
    case 'level_complete': return 'Seviye Tamamlandı!';
    default: return assertNever(state);
  }
}
```

## 2. Branded Types for Domain Primitives

Prevent accidental mixing of identical primitive types (e.g. mixing a 0–11 Pitch Class with a 0–127 MIDI Number):

```typescript
export type Brand<K, T> = K & { readonly __brand: T };

export type PitchClass = Brand<number, 'PitchClass'>; // 0..11
export type MidiNumber = Brand<number, 'MidiNumber'>; // 0..127
export type Hertz = Brand<number, 'Hertz'>;

export function toPitchClass(n: number): PitchClass {
  return (((n % 12) + 12) % 12) as PitchClass;
}

export function toMidiNumber(n: number): MidiNumber {
  if (n < 0 || n > 127) throw new RangeError(`Invalid MIDI: ${n}`);
  return n as MidiNumber;
}
```
