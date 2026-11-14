# Chapter 3: Prompt Crafting Invariants

## Core Idea
Most people who try spaced repetition systems fail within a month. They do not fail because their memory is weak. They fail because their prompt engineering is defective. Writing memory prompts is not transcription or note-taking; it is precision knowledge engineering. When a card is vague, compound, or ambiguous, review times skyrocket, cards turn into leeches, and the user experiences dread. Durable retention requires prompts that adhere to five rigorous invariants: Atomic, Unambiguous, Retrieval-not-Recognition, Context-Rich, and Symmetrical.

## Frameworks Introduced

### The 5 Prompt Invariants

1. **Atomic**:
   - Every card must test exactly one proposition, value, or step.
   - If a question requires remembering two separate things, split it into two cards. Compound cards lead to split recall where the user remembers part A, forgets part B, and suffers scheduling confusion.

2. **Unambiguous**:
   - The question must point to exactly one valid answer.
   - When seeing the question, there should be zero hesitation about what format, level of detail, or specific entity is expected. If you find yourself asking "what is this card asking for?", the card is defective.

3. **Retrieval-not-Recognition**:
   - The prompt must demand the active generation of knowledge from internal memory.
   - Multiple choice tests, obvious sentence completions, and grammatical giveaways test whether an answer looks familiar. Recognition decays rapidly; effortful retrieval builds durable neural pathways.

4. **Context-Rich**:
   - Prompts must include the architectural purpose, governing equation, or mechanism that justifies the fact.
   - Stripped cards that read like raw dictionary terms fail to trigger relevant associative networks when applied in real work.

5. **Symmetrical**:
   - Human memory is directional. Knowing that A implies B does not mean you can recall A when presented with B.
   - Critical relationships must be tested in both directions: given the name, recall the definition and formula; given the formula or mechanism, recall the name and purpose.

### The Atomicity Test (Single Fact Rule)
Apply this test to every card candidate:
- Read the proposed answer. Count the independent factual assertions.
- If the answer contains "and", "or", a numbered list, or multiple clauses, it fails the atomicity test.
- Break the card into separate single-variable prompts immediately.

### The Symmetrical Pairing Protocol
When introducing a paired relationship (e.g. concept X and property Y):
- Prompt 1 (Forward): Given X, what is property Y?
- Prompt 2 (Reverse): Given property Y in system S, which component possesses this property?
- Both prompts must be scheduled independently so the spaced repetition algorithm can calibrate their retention curves separately.

## Key Concepts

- **Cue collision and interference**: When multiple vague cards share similar wording, memory networks collide, producing cross-talk and incorrect answers during reviews.
- **Leech mechanics**: A card that lapses repeatedly (typically 3 to 5 times) without sticking. Leeches are symptoms of violated invariants, almost never user incompetence.
- **The recognition trap**: Feeling confident because an answer looks obvious upon reveal. True retrieval requires generating the answer before looking.
- **The 3-second review benchmark**: An atomic prompt should take between 1 and 3 seconds to recall and verify. If a card takes 10 seconds, it contains multiple ideas and must be split.

## Anti-Patterns

- **The Compound Card**: Asking "What are the three properties of an ACID database transaction?" Reader remembers Atomicity and Durability, forgets Consistency and Isolation, and is forced to mark the entire card failed.
- **The Vague Cue**: Asking "What about Paxos?" Reader has no idea whether the question wants the quorum formula, the leader election protocol, or the paper author.
- **The Cloze-Deletion Crutch**: Blanking out random words in a sentence: "The [...] algorithm was invented in 1974." Reader learns to recognize the grammar of the sentence rather than the mechanics of the algorithm.
- **The Binary Fact**: Asking "Is the Hadamard gate unitary?" Answer is Yes or No. The reader has a 50 percent chance of guessing correctly without understanding unitarity.
- **The Orphan Definition**: Testing a term stripped of its practical utility or systemic context. The reader memorizes words with zero ability to apply them in practice.

## Worked Example: Refactoring a Defective Prompt

### Step 1: The Defective Raw Prompt
A user studying computer architecture writes this single card:
```markdown
Q: What is a write-back cache, how does it handle cache misses, and what is the dirty bit?
A: A write-back cache only writes modified blocks to main memory when they are evicted. On a write miss, it allocates a block and reads it from memory. The dirty bit tracks whether a cache block has been modified since it was loaded.
```

### Diagnostic Audit
- Atomicity: Fails. Contains three independent concepts (eviction policy, write-miss allocation policy, dirty bit role).
- Review Speed: Takes 12 seconds to read and mentally evaluate all three parts.
- Grading Ambiguity: If the reader remembers the eviction policy and dirty bit, but forgets the write-miss allocation behavior, how should the card be scored?

### Step 2: Decomposition into Atomic Propositions
1. Eviction behavior: Modified blocks are written to memory only upon eviction.
2. Allocation behavior on write miss: Block is fetched from memory before writing (write-allocate).
3. Dirty bit state function: Indicates that a cache line differs from backing memory.
4. Clean block eviction behavior: Blocks without dirty bits can be discarded without writing to memory.

### Step 3: Refactored Atomic Cards

```markdown
[Card 1: Eviction Policy]
Q: In a CPU write-back cache, at what point are modified data blocks written to main memory?
A: Only when the block is evicted from the cache to make room for a new line.

[Card 2: Write Miss Handling]
Q: In a write-allocate write-back cache, what operation occurs immediately when a write miss happens?
A: The target cache block is read from main memory into the cache before performing the write.

[Card 3: State Tracking]
Q: In a write-back cache, what condition is indicated when a block's "dirty bit" is set to 1?
A: The cache block has been modified and differs from the copy in main memory.

[Card 4: Symmetrical / Operational Consequence]
Q: In a write-back cache, what optimization is enabled when a block's dirty bit is 0 during an eviction?
A: The block can be overwritten or discarded immediately without writing any data back to main memory.
```

### Audit of Refactored Set
- Each card takes under 3 seconds to answer.
- Each answer is a single unambiguous fact.
- Grading is strictly binary and effortless.
- If the reader struggles with write-miss allocation, only Card 2 lapses; Cards 1, 3, and 4 continue progressing smoothly on their retention curves.

## Key Takeaways
1. Treat prompt authoring as precision software engineering. Bad prompts crash the memory system.
2. Adhere to the 5 Invariants: Atomic, Unambiguous, Retrieval-not-Recognition, Context-Rich, Symmetrical.
3. Keep review latency under 3 seconds per card. If a card takes longer, split it.
4. Never tolerate compound cards with multi-part answers. One card, one proposition.
5. Immediately delete or refactor leeches that fail repeatedly rather than fighting broken cards.

## Connects To
- [ch01-mnemonic-medium-architecture.md](ch01-mnemonic-medium-architecture.md): How these prompts integrate into narrative essays.
- [ch02-working-memory-augmentation.md](ch02-working-memory-augmentation.md): How atomic prompts build zero-latency retrieval.
- [cheatsheet.md](../cheatsheet.md): Prompt smells and quick diagnostic rules.
- [patterns.md](../patterns.md): Pattern 2 gives the full step-by-step refactoring recipe.
