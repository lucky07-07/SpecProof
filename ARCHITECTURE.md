# How a catalog revision becomes exportable

The operator API and the research experiment share the evidence selector and Omega runner. Live requests use the operator database. Recorded mode opens hash-bound historical outputs. Neither mode writes to a merchant storefront.

```mermaid
flowchart LR
  A[Listing and optional draft] --> B[Validated request and revision]
  B --> C[Omega workflow]
  C --> D[Extract candidate phrases]
  D --> E[Review item and property]
  E -. selected disputes .-> Q[Local Qwen]
  Q -. advice .-> F[Acceptance policy]
  E --> F
  F --> G[SQLite staging transaction]
  G --> H[Readback and evidence checks]
  H --> I[Operator review and export]
  C -. spans .-> J[Future AGI TraceAI]
  H -. local checks and optional hosted grade .-> K[Future AGI evaluations]
```

## Who makes each decision?

| Boundary | Implementation | Decision |
|---|---|---|
| Request | [Contract](trust/contract.py), [server](trust/server.py), [store](trust/store.py) | Accept 1–25 products, validate categories and fields, reject duplicate IDs, bind retries to a request key |
| Coordination | [Service](trust/service.py), [Omega](specproof/omega.mjs), [supervisor](specproof/workflow.py) | Start and replace processes, advance five tool steps, persist and resume the SDK checkpoint |
| Proposals | [Worker](trust/worker.py), [consensus](v2/consensus.py), [evidence](v2/evidence.py) | Find competing phrases, test source identity and roles, route selected disputes to [optional advice](v2/reason.py) |
| Acceptance | [Ledger](v2/ledger.py) | Accept, retain, withhold or escalate. Verify evidence before writing. A submitted value is compared to independent selection. The user draft never gets authority over the database |
| Readback | [Runtime](v2/runtime.py), [records](trust/records.py) | Check revision, offsets, schema, journal and active content. A withdrawal is compensating history. The audit keeps failed decisions |
| Evaluation | [Trace and evaluation adapter](v2/observe.py), [offline scoring](v2/score.py) | Local FI comparisons check explicit conditions. Optional hosted Turing Flash assesses emitted claims. Labels are used after decisions for benchmark scoring |

## Where a restart matters

```mermaid
sequenceDiagram
  participant S as Supervisor
  participant O as Omega worker A
  participant L as Local ledger
  participant R as Omega worker B
  S->>O: Run the saved request
  O->>S: Persist checkpoint before staging
  O->>L: Commit product and journal
  S--xO: Interrupt before the next checkpoint
  S->>R: Resume saved checkpoint
  R->>L: Retry the same stage
  L-->>R: Reuse matching committed effect
  R->>L: Read back and verify
  R-->>S: Finish
```

The SDK runs a declared workflow using `AgentWorkflowRunner.run` or `resume`. The Python supervisor handles durable tool effects and stores checkpoints after a completed superstep. A stop before the first checkpoint starts again from persisted input. A stop after a commit can repeat a tool. A unique job and item constraint plus revision and journal checks keep matching retries idempotent. The system makes no exactly-once promise for model calls, external writes or resubmission with a different key.

## Two comparison boundaries

A live user draft or Qwen baseline is displayed beside the selected value. The protected value inside the policy is the ranker's candidate. The correction-quality evaluation compares changed fields against that ranker. The overview's recorded corrections compare the raw Qwen baseline with the final output. The denominators differ.

The recorded matches export uses reference labels and is explicitly diagnostic. Use the audit or frozen predictions for all scored decisions. Live exports select by source checks only and exclude withdrawn and held revisions. An operator chooses how to use a staged file.

The [research architecture notes](LEGACY_ARCHITECTURE.md) preserve the research design. See [deployment](trust/docs/DEPLOYMENT.md) for worker isolation, authentication and the single-workspace boundary.
