# How a supplier record becomes a review decision

The serving path has one worker, one source checker and one export gate. The reviewer sees a separate suggestion. For description-free inputs the suggestion can use a short title segment or color. For richer inputs it uses checked evidence, with a supported ranker hint for gaps outside the five primary fields. Conflicts block hints. The current decision must match the requested field set and the record values before staging. Archived prompts and model comparisons are regression fixtures. The unused standalone generation client has been removed.

```mermaid
flowchart TD
  A[Supplier listing and draft] --> B[Authenticated API and schema check]
  B --> C[Omega workflow]
  C --> D[Typed candidates and learned spans]
  D --> E[Check source offsets, ownership and conflicts]
  E --> F{Draft passes?}
  F -->|No| G[Investigate missing or disputed values]
  F -->|Yes| H[Protect supported values]
  G --> H
  H --> I[Check regression and re-evaluate]
  I --> J[(SQLite journal and private staging)]
  J --> K[Reopen record and verify quotes]
  K --> L{All required checks passed?}
  L -->|Yes| M[Ready JSON for human export]
  L -->|No| N[Review queue]
  J -. Durable checkpoint .-> C
  C -. Spans and grades .-> O[Future AGI]
```

**One service.** The browser uses the same authenticated HTTP API as a client. The supervisor serializes work on an isolated Python worker. A Node process runs the real Omega workflow in [omega.mjs](specproof/omega.mjs). Python tools implement extraction, review, repair, staging and verification. The model cannot choose endpoints or write to the database.

**One policy.** [Field selection](trust/pipeline.py) restricts results to requested attributes. Typed evidence, dictionaries, sequence tags and a trained ranker supply candidates. Title hints support review only. The code checks source revisions, exact spans, units, nearby qualifiers, contradictions and product context. A second source check runs on failed drafts. Calibrated selection and protected-value checks limit edits. The checker is separate code over the original source, though it shares candidates and cannot independently establish truth.

**One store.** [SQLite](trust/store.py) persists inputs, idempotency records, proposals, checkpoints, events, assessments, staged records and a linked journal. A stop after commit but before acknowledgement resumes the last durable Omega checkpoint. Repeating a stage must match the stored revision. Operator withdrawal is a compensating journal entry. Duplicate prevention is per job and source revision, without cross-job or external-store guarantees. The journal is auditable, without external tamper-proof anchoring.

**Evaluation boundary.** Local Future AGI equality checks instrument draft completeness, protected claims, source checks and readback. Opt-in Turing Flash checks the first product before and after correction. Failed or unavailable grades hold the row in hosted mode. Other unsampled rows cannot qualify in that mode. A trace receipt requires an ID match from the provider. Trace export and grounding success are independent events.

**Export boundary.** [The final gate](trust/catalog.py) checks required fields, active commit, grades, evidence revision, quote offsets and withdrawal. The source-checked values endpoint can include partial products. Only the feed endpoint represents complete ready records. It returns a conflict when none qualify. This service has no storefront publisher.

Live export requires a measured initial check, passing regression and post-correction checks, plus measured schema, readback and evidence results. A failed initial check can start a correction. A missing check, stale passing score with error status, duplicate field or incomplete quotation holds the row. Historical fixtures can be inspected but cannot enter the live feed.

See [OpenAPI](trust/docs/openapi.json) and [the measured example](submission/evidence/film.json).
