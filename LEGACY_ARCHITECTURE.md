# SpecProof 2.0 architecture

The product boundary is a private staging catalog. Every operation consumes an immutable listing revision. Every nonempty claim is tied to a source substring. Execution can prove which text was used and what was committed. The listing can still be wrong and the selector can still misinterpret it.

## Execution path

```text
Listing → Omega input and durable workflow state
          ├─ Extract → rules, CRF, span ranker, typed spans, alignment
          ├─ Review  → route a bounded set of disputed candidates to Qwen
          ├─ Repair  → compare with ranker, enforce locks, recheck source
          ├─ Stage   → append decision journal and write once in SQLite
          └─ Verify  → reopen, replay, schema and evidence checks, sample grading
                            ↓
                private revision or withdrawal
```

The existing [Omega worker](specproof/omega.mjs) imports the real `@future-agi/omega-core` 1.15.3 runner. Its internal legacy workflow name and tool descriptions are unchanged. Python [v2.runtime.Runner](v2/runtime.py) supplies the new tool bodies through the existing message protocol. The workflow is deterministic orchestration. A language model can advise on disputed fields. It cannot issue actions, change the tool order or supply missing values. See [Omega workflow execution](https://docs.futureagi.com/docs/omega/concepts/workflow-execution/).

### Extraction and agreement

1. The original dictionary-based rules and per-category sequence models produce spans. An ExtraTrees ranker trained on out-of-fold proposals estimates match and absence support. The original ranker baseline takes the first span at support ≥ 0.40.
2. [Typed extraction](v2/evidence.py) also reads titles and descriptions for structural roles, including brand positions, color variants, stock labels, unit markers, yields and pack counts. Removed seller, optional accessory and instruction passages are replaced with spaces to preserve offsets. No reference metadata is available to the tools.
3. Equal case-folded, whitespace-normalized spans merge provenance. Canonical forms provide a separate comparison for units and conflicting values. Checks reject untrusted text, compatibility references, measurements assigned to the wrong property, invalid identifiers and specific category conflicts. They are heuristic. Description boundaries and equivalent quantities can still fool them.
4. [Consensus](v2/consensus.py) takes the stronger learned or structural support. Rule and sequence agreement adds 0.035. Weak roles incur an absence penalty. A dictionary-only proposal without structural support is capped at 0.48. Scores are clipped before calibration. These correlated signals are not independent votes.
5. For the five selected Office Products fields, a monotonic isotonic curve uses 137 aligned candidates from 40 separate calibration listings and 81 evenly spaced identity prior points. Elsewhere the raw score remains. A score is an estimate, not a correctness certificate.

### Selective review and safety

[Routing and arbitration](v2/reason.py) skip clearly locked, contradictory and high-confidence fields. A candidate with score in [0.24, 0.80) may trigger a request if there is a close competitor, a risky field or absence support above 0.23. At most three fields with up to three candidates each share one request. The constrained JSON reply selects an index or NONE. The model receives masked listing text and permitted values. A successful vote adds 0.105 to selection priority. It cannot create a value or alter evidence offsets.

The local Qwen3 4B Instruct request uses seed 42, temperature zero and a 110-token generation limit. Attempts share a conservative 3,000-token reservation and a 30-second elapsed budget. The client checks elapsed time and reported usage before accepting a response. Socket timeouts and reservation estimates are not OS-level resource isolation. Invalid replies and eligible transient errors get at most one retry. Offline, oversized or failed requests pass no advice to deterministic selection. A lack of sufficient evidence leaves the field blank. There is no recursive repair call.

### Evidence-Locked Transactional Correction

The [selector](v2/consensus.py) records the old ranker value, best proposal, preflight value, risks, lock status, vote, chosen result and reason. A lock requires role support plus either a strong typed observation or adequate learned support with sequence corroboration and low absence risk. A replacement for a locked claim needs strong typed support and a confidence improvement **greater than 0.12**. Conflicting strong explicit values on checked fields take priority and trigger escalation. Risk is one minus the candidate confidence. It estimates candidate error, not a causal probability of regression.

| Decision | Effect |
|---|---|
| Accept | Keep an independently checked candidate, including unchanged claims |
| Reject | Preserve the earlier protected claim |
| Abstain | Leave an unsupported field empty |
| Escalate | Withhold the contradictory property for review |
| Roll back | Restore a supported prior value or remove a failed candidate |
| Withdraw | Append a compensating record invalidating an entire staged revision |

[Finalization and journal](v2/ledger.py) repeat deterministic selection, independently verify source slices, regenerate strong typed evidence and check lock overrides. These checks share some code with selection. They are independent of the LLM verdict, not independent human semantic adjudication.

An immediate SQLite transaction appends plan, decision and commit records and performs a unique insert keyed by job and product with a source revision check. Exact retries are idempotent. A changed retry fails. Update and delete triggers protect the journal, whose links include the prior digest. Replay requires valid ordering, source revision, digests, field checks and persisted values. A withdrawal causes replay to return no active result. Consumers must use replay rather than reading historical staged rows directly. SQLite administrators can replace a local database. This is a local tamper-evident history without a trusted external timestamp or write-once storage.

### Recovery and observability

The worker must acknowledge each checkpoint before moving on. A crash after staging but before acknowledgement repeats the same commit. The supervisor can start up to three workers. The [natural run](v2/reports/natural.predictions.run.json) stopped PID 23460 and resumed at stage in PID 26036. The [independent verifier](v2/check.py) checked one plan, decision and commit per product. This test covers the worker boundary. A machine failure between model response and checkpoint can repeat inference. Starting a new live job intentionally creates a new revision.

[Monitoring](v2/observe.py) uses FI instrumentation with OpenTelemetry and the FI evaluation SDK. The project is `specproof-consensus-v2`. A decision span carries a source digest, routing status, call count, tokens and duration. Per-field events include action hashes, status, confidence, lock and rationale. The durable JSONL and SQLite records contain the full evidence. Local span summaries omit field events. Hosted trace receipts check that the requested root ID comes back from the service. They do not audit every remote event individually.

- FI local `json_schema` checks required fields and value types. Local `equals` compares readback and source-check outcomes. A failed scored integrity check triggers withdrawal and stops execution. A raised verification exception stops export and requires investigation.
- [Label-based evaluation](v2/score.py) uses local `equals` to test exactness, lack of wrong fills, changes from the span ranker and preservation of correct fields. These are custom comparisons. A correct blank can pass a no-wrong-fill check even if other values were missed.
- Hosted `groundedness` uses Turing Flash for a fixed sample. A negative review flags the staged revision for inspection. A disabled service, failed request or missing grade is recorded separately. Hosted outcomes never modify benchmark labels or primary scores. See [groundedness](https://docs.futureagi.com/docs/evaluation/builtin/groundedness), the [metric registry](https://docs.futureagi.com/docs/sdk/evals/metrics/) and [SDK evaluation](https://docs.futureagi.com/docs/sdk/evals/evaluate/).

### Integration contract

Send 1–25 rows with unique string IDs, a supported category, title and optional description. See [example input](v2/example.json). Use the [CLI instructions](EXPERIMENTS.md) for real Omega execution. For in-process integration, the following extracts and verifies a pending proposal only.

```python
import json
from specproof.data import DATA
from specproof.server import validate
from v2.consensus import Consensus
from v2.reason import arbitrate
from v2.ledger import finalize

engine = Consensus()
schemas = json.loads((DATA / "fields.json").read_text())
def propose(row, local_ollama=None):
    source = validate({"rows": [row]}, schemas)[0]
    plan = engine.extract(source)
    review = arbitrate(source, plan, local_ollama)
    return finalize(source, plan, review["advice"])
```

A claim contains field, source ID, revision, original value, provenance, raw score, confidence, status, conflicts, candidates, correction history and rationale. Evidence contains the exact quote, source column, source identifier, revision and zero-based half-open character offsets. Use Unicode code-point offsets when porting to a browser. The actual live command adds persistence, FI checks and workflow recovery. Keep hosted credentials outside the project. Only use public or de-identified listings. Local records are unencrypted.
