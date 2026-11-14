# Patterns and protocols: self-determination theory

Operational recipes for motivation audits, autonomy-supportive system architecture, feedback de-controlling, and acute need restoration from Ryan & Deci (2017).

## Pattern 1: Motivation taxonomy audit

Audit and classify the regulatory drivers behind personal or team tasks across the Organismic Integration Theory (OIT) continuum, identifying hidden compliance drag and introjected volatility.

### Trigger
An individual or team experiences chronic procrastination, erratic output spikes followed by collapse, heavy reliance on reminders and bonuses, or post-launch burnout.

### Mechanics and procedure
1. **Catalog active tasks and workstreams**: List all recurrent responsibilities, active projects, and operational habits over the preceding 30 days.
2. **Apply the diagnostic regulatory probe**: For each cataloged task, ask the diagnostic question: *"Why do I (or the team) actually execute this task?"* Record the raw, unedited response.
3. **Classify each response into the OIT taxonomy**:
   - *Amotivation*: "I don't know why we do this; it feels pointless, and nothing changes anyway."
   - *External regulation*: "To get the bonus, to avoid a reprimand from leadership, or because the process document demands it."
   - *Introjected regulation*: "Because I would feel guilty and lazy if I skipped it, or to prove I am competent enough to belong here."
   - *Identified regulation*: "Because this task prevents data corruption in production, which directly supports my goal of building reliable systems."
   - *Integrated regulation*: "Because systematic craftsmanship and operational integrity define how I build software."
   - *Intrinsic motivation*: "Because solving this specific optimization problem is fascinating and fun in itself."
4. **Calculate the Autonomous Regulation Ratio (ARR)**:
   - Let $N_{\text{controlled}} = N_{\text{external}} + N_{\text{introjected}}$.
   - Let $N_{\text{autonomous}} = N_{\text{identified}} + N_{\text{integrated}} + N_{\text{intrinsic}}$.
   - Compute:
     $$\text{ARR} = \frac{N_{\text{autonomous}}}{N_{\text{autonomous}} + N_{\text{controlled}}}$$
   - If $\text{ARR} < 0.60$, the system is in an unstable compliance regime prone to burnout and metric evasion.
5. **Execute regulatory remediation**:
   - For *External* tasks: Either eliminate them, automate them, or supply a transparent rationale that anchors the task to a real outcome.
   - For *Introjected* tasks: Decouple the task from self-esteem. Reframe the goal around functional utility rather than moral worth.
   - For *Amotivated* tasks: Immediately cease the task or break it into micro-steps to test if competence can be restored.

### Trade-offs
- Candid introspection exposes misalignments between personal values and organizational demands, forcing difficult scoping conversations.
- Acknowledging that certain tasks lack intrinsic interest prevents manipulative cheerleading, but requires managers to design clear operational rationales.

### Failure modes
- **Introjection disguised as identification**: Labeling self-coercive "shoulds" as core personal values because the person feels ashamed admitting they find the work tedious.
- **Intrinsic perfectionism**: Demanding that every mundane maintenance task feel joyous, rather than stabilizing necessary chores as identified regulation.

---

## Pattern 2: Autonomy-supportive architecture design

Structure work environments, task delegation models, and software interfaces to maximize volition, minimize heteronomy, and support internal locus of causality.

### Trigger
Designing a new project workflow, delegating a complex codebase, writing developer tooling, or structuring a remote team operating cadence without resorting to micromanagement.

### Mechanics and procedure
1. **Deliver meaningful rationale**:
   - Never issue a raw directive or constraint without explaining the operational context.
   - State the technical necessity, downstream dependencies, and real-world impact.
   - Example: Instead of "All PRs must include 80% test coverage", use "We enforce unit tests on this billing module because silent rounding errors cause legal compliance failures and customer billing disputes."
2. **Acknowledge friction and negative emotions**:
   - Validate that the required task is tedious, awkward, or frustrating.
   - Acknowledging resistance eliminates the need for the actor to stage oppositional defiance to prove their agency.
   - Example: "Writing migration scripts for legacy schemas is slow and tedious work. The tooling is clunky, and the friction is real."
3. **Maximize decision latitude within clear boundaries**:
   - Fix the interface boundary or outcome standard, but grant complete freedom over the execution method:
     - Method choice: Allow engineers to select their own libraries, design patterns, and debugging tools.
     - Pacing choice: Allow self-scheduled execution windows rather than rigid hourly checkpoints.
     - Social choice: Permit solo deep work or collaborative pairing at the practitioner's discretion.
4. **Purge controlling language from all documentation and communications**:
   - Audit specs, tickets, and messages for coercive words: *must*, *should*, *have to*, *required*, *demanded*, *expected*.
   - Replace with descriptive, informational alternatives: *to achieve X, we need Y*, *consider approach A or B*, *the system requires Z to avoid state corruption*.
5. **Eliminate ambient surveillance**:
   - Strip out activity monitors, keyboard loggers, idle-time detectors, and public status trackers.
   - Replace surveillance with asynchronous milestone verification based purely on finished pull requests and passing test suites.

### Trade-offs
- Requires significant upfront thought from system architects and leads to articulate clear rationales rather than relying on positional authority.
- Increases variability in local code style and implementation paths, requiring strong interface contracts rather than uniform mechanical templates.

### Failure modes
- **Faux autonomy**: Offering trivial cosmetic choices (picking an avatar or ticket color) while tightly micromanaging technical architecture and code structure.
- **Neglect disguised as autonomy**: Granting total freedom without providing clear boundaries, documentation, or responsive support, causing amotivation and paralysis.

---

## Pattern 3: Feedback de-controlling protocol

Transform gamified, coercive, or surveillance-driven telemetry into competence-supportive, informative feedback that preserves internal locus of causality.

### Trigger
A productivity application, developer dashboard, code review process, or CI pipeline produces anxiety, metric gaming, shortcut taking, or resentment through streaks, badges, or public rankings.

### Mechanics and procedure
1. **Inventory all telemetry channels**: Map every score, badge, streak counter, notification alert, and review comment emitted by the system.
2. **Strip out normative and social comparison mechanisms**:
   - Delete public team leaderboards, commit rankings, and velocity comparisons.
   - Replace comparative metrics with self-referenced progress curves showing the individual's or team's trajectory against their own historical baseline.
3. **Eliminate streak reset penalties**:
   - Remove "streak lost" resets, broken-chain alerts, and freeze-token purchase prompts.
   - Replace consecutive-day counters with cumulative volume metrics (e.g. "48 coding sessions completed this quarter" instead of "12-day streak").
4. **Decouple operational telemetry from managerial evaluation**:
   - Ensure diagnostic tools (linters, profilers, test coverage analyzers) emit output privately to the practitioner during the work loop.
   - Prevent intermediate diagnostic data from being aggregated into executive review dashboards.
5. **Shift feedback from push notifications to on-demand pull**:
   - Disable intrusive reminders and nagging alerts ("You haven't pushed code today!").
   - Enable on-demand CLI commands or local dashboards that the developer invokes when they are ready for diagnostic feedback.
6. **Rewrite feedback text to be purely informational and descriptive**:
   - Replace person-level or controlling statements with objective physical criteria:
     - Controlling: "Your function is too long and violates company standards. Refactor it."
     - Informational: "`process_payment()` spans 140 lines and has a cyclomatic complexity of 18. Splitting into 3 sub-functions will reduce branch paths."

### Trade-offs
- Removes artificial short-term dopamine spikes and synthetic engagement spikes that executive dashboards often celebrate.
- Requires reliance on the genuine competence and craft of practitioners rather than automated behavioral compliance levers.

### Failure modes
- **Feedback starvation**: Removing all feedback in an attempt to eliminate controlling pressure, leaving the actor blind to their operational effectance.
- **Shadow surveillance**: Telling practitioners that metrics are private while secretly collecting and reviewing telemetry for performance reviews.

---

## Pattern 4: Need-restoration intervention

Diagnose acute basic psychological need thwarting in an individual or team and execute targeted interventions to restore autonomy, competence, and subjective vitality.

### Trigger
An engineer, designer, or entire squad displays acute vitality collapse, chronic procrastination, cynical detachment, malicious compliance, or sudden oppositional defiance.

### Mechanics and procedure
1. **Halt external pressure immediately**:
   - Declare an operational circuit breaker. Pause non-essential feature deadlines and suspend status meetings for 24 to 48 hours.
   - Remove immediate evaluative threats and managerial surveillance.
2. **Execute the three-factor need diagnostic probe**:
   Conduct an informal, private diagnostic inquiry across the BPNT triad:
   - *Autonomy probe*: "Do you feel like you are being forced to build things in ways you disagree with, or that your time is not your own?"
   - *Competence probe*: "Are you stuck on problems where you receive zero clear feedback, or where the expectations are impossible to verify?"
   - *Relatedness probe*: "Do you feel isolated, blamed for problems, or treated purely as a task-processing resource?"
3. **Apply targeted restorative countermeasures**:
   - *If Autonomy is thwarted*:
     - Grant immediate unilateral veto power over the next technical task.
     - Allow the person to pick one project or refactoring target of their own choosing.
     - Remove all procedural sign-offs for that specific task.
   - *If Competence is thwarted*:
     - Scope down the task to a small, calibrated slice with immediate local verification.
     - Pair with an expert who provides low-pressure technical scaffolding.
     - Ensure the actor gets a clean green test or working prototype within 2 hours.
   - *If Relatedness is thwarted*:
     - Conduct a non-evaluative listening session with zero defensiveness from leadership.
     - Establish a shared cooperative goal where outcomes are collective rather than individualized.
4. **Facilitate autonomous vitality replenishment**:
   - Encourage volitional engagement with a restorative task or low-stakes exploration rather than passive vegetative idle time.
   - Allow unstructured exploration in a sandbox environment without deliverables.
5. **Fix the structural environmental defect**:
   - Update organizational rules, remove the micromanaging checkpoint, or re-architect the brittle codebase that caused the need thwarting initially.

### Trade-offs
- Requires teams and managers to pause feature velocity in the short term to repair underlying human capacity.
- Forces leadership to look at organizational architecture rather than blaming individual stamina or resilience.

### Failure modes
- **Superficial wellness theater**: Offering company perks, pizza parties, or meditation subscriptions while leaving toxic micromanagement and impossible deadlines in place.
- **Premature resumption of pressure**: Restarting high-stakes sprints before psychological vitality and basic need satisfaction are stabilized.
