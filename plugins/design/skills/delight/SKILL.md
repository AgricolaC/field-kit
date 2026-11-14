---
name: delight
description: Design and synthesize interactive UI sound effects and audio micro-interactions with Web Audio API.
disable-model-invocation: true
---

# UI Sound Design & Web Audio Engineering

Programmatic audio design and real-time sound synthesis using the native Web Audio API.

## Core Audio Lifecycle & Autoplay Handling

Mobile browsers (iOS Safari and Android Chrome) require a user gesture (`pointerdown` / `click`) to initialize or resume the `AudioContext`.

```javascript
class SoundEngine {
  constructor() {
    this.ctx = null;
    this.masterGain = null;
  }

  init() {
    if (!this.ctx) {
      const AudioCtx = window.AudioContext || window.webkitAudioContext;
      this.ctx = new AudioCtx();
      this.masterGain = this.ctx.createGain();
      this.masterGain.gain.value = 0.8;
      this.masterGain.connect(this.ctx.destination);
    }
    if (this.ctx.state === 'suspended') {
      this.ctx.resume();
    }
  }
}
```

## Zero-Leak Voice Synthesis Patterns

Always disconnect and stop audio nodes after their envelope completes to prevent audio thread memory leaks:

```javascript
// Pluck / Key synthesis with exponential decay
playPluck(freq, duration = 0.8, peak = 0.25) {
  this.init();
  const t0 = this.ctx.currentTime;
  
  // Harmonic overtone stack for acoustic warmth
  const harmonics = [[1, 1.0], [2, 0.22], [3, 0.08]];
  
  harmonics.forEach(([mult, amp]) => {
    const osc = this.ctx.createOscillator();
    const gain = this.ctx.createGain();
    
    osc.type = 'triangle';
    osc.frequency.setValueAtTime(freq * mult, t0);
    
    osc.connect(gain);
    gain.connect(this.masterGain);
    
    // Attack & exponential decay envelope
    gain.gain.setValueAtTime(0.0001, t0);
    gain.gain.linearRampToValueAtTime(peak * amp, t0 + 0.012);
    gain.gain.exponentialRampToValueAtTime(0.0001, t0 + duration);
    
    osc.start(t0);
    osc.stop(t0 + duration + 0.05);
    
    // Garbage collection safety
    setTimeout(() => {
      osc.disconnect();
      gain.disconnect();
    }, (duration + 0.1) * 1000);
  });
}
```

## Sound Design Recipes

1. **Tap / Click Chime**: Sine wave at 880Hz ($A5$), 80ms duration, quick exponential drop.
2. **Success Chime**: Triad arpeggio ($C5 \to E5 \to G5$), 120ms gap, gentle release.
3. **Error Thud**: Low triangle at 110Hz ($A2$) with pitch drop to 60Hz over 150ms.
4. **Polyphonic Chord Strum**: Micro-stagger notes by 20–30ms intervals to simulate natural human strumming.

## Audio Engineering Rules

- Never create a new `AudioContext` on every sound event. Keep a single singleton context.
- Cap master gain to $\le 0.85$ to avoid digital clipping when playing polyphonic chords.
- Always ramp gains with `linearRampToValueAtTime` or `exponentialRampToValueAtTime`; never jump gain instantly (prevents speaker popping).
