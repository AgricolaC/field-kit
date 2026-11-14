# Cheatsheet: Slow Productivity

Fast judgment rules, numerical thresholds, diagnostic tables, and pacing templates from Cal Newport (2024).

---

## 1. Fast judgment rules

### Workload capping rule
Maintain at most three active projects concurrently:
- One primary deep focus project (receives 70% of focused cognitive energy).
- One secondary support project (receives 20% of effort, moving steadily).
- One small administrative or maintenance obligation (consumes remaining 10%).

Any fourth project must wait in the holding tank. Adding a fourth project triggers context collapse and reduces output on the first three.

### Overhead tax equation
Every active commitment carries an ongoing communication footprint:

$$T_{\text{overhead}} = \sum_{i=1}^{N} (m_i + e_i + c_i)$$

Where:
- $N$ is the number of active projects.
- $m_i$ is weekly meeting time for project $i$.
- $e_i$ is weekly email and message volume for project $i$.
- $c_i$ is context-switching recovery cost, estimated at 15 to 25 minutes per interruption.

When $N$ exceeds 3, $T_{\text{overhead}}$ expands superlinearly, leaving zero hours of continuous focus for deep execution.

### Project velocity and Little's Law
Knowledge work cycle time follows Little's Law:

$$\text{Cycle Time} = \frac{\text{Work-In-Progress (WIP)}}{\text{Throughput}}$$

Reducing active WIP directly reduces cycle time. Processing 2 projects sequentially completes both faster than attempting to advance 6 projects simultaneously.

### The calendar protection heuristic
Block 3-hour deep execution blocks at least 4 mornings per week before scheduling administrative calls or meetings. If an unbroken 3-hour block cannot be preserved, refuse the new commitment or drop an existing one.

---

## 2. Pseudo-productivity diagnostic checklist

Review these 10 operational signals to detect pseudo-productivity traps.

| # | Diagnostic check | Critical threshold | Detection signal | Immediate corrective action |
|---|---|---|---|---|
| 1 | Communication latency reflex | Checked every < 30 min | Checking Slack, Teams, or email between active tasks. | Institute 2 bounded 45-minute daily admin sprints. Close clients outside sprints. |
| 2 | Calendar congestion ratio | > 25% of working week | More than 10 hours of recurring status and sync meetings weekly. | Cancel status meetings. Replace with asynchronous written logs. |
| 3 | Focus fragmentation | 0 blocks > 2.5 hours | Calendar looks like Swiss cheese with 30-minute gaps. | Consolidate all meetings into two afternoons per week. Protect mornings. |
| 4 | Push-based task intake | > 0 tasks auto-accepted | Inbound emails or requests go directly into active to-do list. | Route all inbound requests into an external holding tank. |
| 5 | Concurrent project count | > 3 active projects | Juggling multiple simultaneous deliverables with competing stakeholders. | Freeze lower-priority projects. Move them back to holding tank until active slot opens. |
| 6 | Activity-as-output illusion | High churn, 0 assets | Measuring day by tickets resolved or emails cleared rather than milestone progress. | Track weekly production of tangible, durable assets instead of hours logged. |
| 7 | Flat cadence fallacy | 52 identical weeks | Expecting uniform high output every single week without rest or consolidation. | Plan quarterly seasonality with designated maintenance and quiet months. |
| 8 | Premature shipping pressure | Shipping compromised craft | Cutting quality corners to hit an arbitrary deadline. | Extend timeline or trim scope. Protect craft standards as the primary asset. |
| 9 | Ad-hoc coordination loops | > 3 back-and-forth messages | Long chat chains to schedule a call or clarify simple questions. | Implement office hours or process-centric structured email templates. |
| 10 | Administrative bleed | Morning admin work | Processing email during peak morning cognitive energy. | Defer all email processing until after the morning deep work block. |

---

## 3. The 3 principles implementation matrix

| Principle | Core mechanism | Concrete tactics | Quantitative threshold | Target outcome |
|---|---|---|---|---|
| **1. Do Fewer Things** | Active commitment capping | - Hard WIP limit of 2 to 3 projects.<br>- Holding tank queue management.<br>- Say no by offering alternative resources.<br>- Auto-decline low-leverage committees. | Active WIP $\le 3$. Max 1 deep creative project at once. | Zero cognitive overload. Elimination of administrative overhead drag. |
| **2. Work at a Natural Pace** | Rhythm variation across scales | - Daily creative ceiling of 3 to 4 hours.<br>- Weekly quiet days with zero meetings.<br>- Seasonal alternation between sprint and rest.<br>- 5-year project planning horizons. | Max 4 hours daily deep focus. Minimum 1 quiet day weekly. | Sustained career endurance without burnout. Compounded output quality. |
| **3. Obsess Over Quality** | Craftsmanship as leverage | - Dedicated high-grade workspace and tools.<br>- Candidate output review by trusted peers.<br>- Refuse to ship premature compromises.<br>- Seven-day cooling period before final release. | Top 10% quality benchmark in domain. 100% peer review pass. | Market autonomy, pricing power, and institutional leverage to reject trivia. |

---

## 4. WIP limits and holding tank queues

```
INBOUND REQUESTS (Slack, Email, Meetings, Ideas)
                   │
                   ▼
       ┌───────────────────────────────┐
       │     EXTERNAL HOLDING TANK     │  <-- Transparent, prioritized backlog.
       │  (Uncommitted, no start date) │      No active cognitive footprint.
       └──────────────┬────────────────┘
                      │
           Pull only when slot opens
                      │
                      ▼
       ┌───────────────────────────────┐
       │         ACTIVE QUEUE          │  <-- Hard Cap: Max 3 Projects.
       │  [Project 1: Primary Deep]    │      (1 Primary, 1 Secondary, 1 Admin)
       │  [Project 2: Secondary]       │
       │  [Project 3: Maintenance]     │
       └──────────────┬────────────────┘
                      │
                   Complete
                      │
                      ▼
       ┌───────────────────────────────┐
       │       COMPLETED ARCHIVE       │  <-- Finished durable assets shipped.
       └───────────────────────────────┘
```

### Transition rules
1. **Never push**: Incoming requests never enter the active queue directly.
2. **One in, one out**: A holding tank item can only enter the active queue when an active project completes or is officially abandoned.
3. **Transparent depth**: Stakeholders can view the holding tank, seeing their item position relative to other queued work.

---

## 5. Seasonality planning templates

### Daily rhythm template
- **08:30 - 11:30 (Deep Craft Block, 180 min)**: Phone in another room, messaging closed. Single-task execution on Primary Deep Project.
- **11:30 - 12:15 (Administrative Sprint 1, 45 min)**: Process urgent inbox items, clear blockers, triage new requests into holding tank.
- **12:15 - 13:15 (Lunch and Physical Reset, 60 min)**: Screen-free break, walk outdoors.
- **13:15 - 15:15 (Secondary Project or Collaboration, 120 min)**: Code review, team meetings, or Secondary Project progress.
- **15:15 - 16:00 (Administrative Sprint 2 and Shutdown, 45 min)**: Send final updates, review next day schedule, complete formal daily shutdown.

### Weekly rhythm template
- **Monday**: Weekly queue review, holding tank reprioritization, setup work. Low creative pressure.
- **Tuesday**: Core execution day. Protected morning block, afternoon collaboration.
- **Wednesday**: Focus day. Maximum creative throughput, zero meetings allowed.
- **Thursday**: Core execution day. Protected morning block, afternoon office hours.
- **Friday**: Administrative cleanup, learning, reading, retrospective, weekly shutdown by 15:00.

### Annual and quarterly seasonality template
- **Q1 (Sprint Quarter, Jan - Mar)**: Deep project execution. Ship major release or manuscript.
- **Q2 (Consolidation Quarter, Apr - Jun)**: Maintenance, customer feedback, documentation, small improvements.
- **Q3 (Summer Reset, Jul - Aug)**: Exploration, reading, learning new tools, half-day Fridays, quiet pacing.
- **Q4 (Sprint Quarter, Sep - Nov)**: Second major deep project execution.
- **December (Year-End Review)**: Retrospective, holding tank purge, planning five-year horizon.

---

## 6. Red flags of cognitive overextension

| Red flag symptom | Underlying pathology | Immediate recovery protocol |
|---|---|---|
| Dreading opening email or chat apps | Administrative overhead exceeds processing bandwidth | Declare an email bankruptcy weekend. Set auto-responder. Batch process in two 30-minute blocks. |
| Working 50+ hours while core project stalls | Pseudo-productivity trap; visible activity crowded out deep focus | Pause all non-primary projects immediately. Lock 3-hour morning blocks for the next 10 days. |
| Constant low-grade anxiety during downtime | Open cognitive loops from untracked commitments | Conduct a full capture into holding tank. Enforce strict WIP limit of 2 items. |
| Making careless errors in core technical craft | Cognitive fatigue from relentless context switching | Take 2 consecutive quiet days with zero meetings and zero communication. Sleep 8+ hours. |
| High resentment toward incoming requests | Lack of firm boundaries and missing refusal protocols | Deploy standardized refusal templates. Publish office hours link instead of accepting ad-hoc meetings. |
