# Questions for the live review

**Are the two 97% results the same experiment?**

No. One measures field F1 on 112 natural Best Buy listings. The other measures a reduction in absent fills from 38 to 1 versus raw Qwen on 48 altered listings. Guarded rules also reached one. Neither result estimates production impact. The [matched replays](BENCHMARK_RESULTS.md) preserve the stronger competitors.

**Why would a business use this if rules win?**

Use simple rules where the supplier format is predictable. The operational problem is deciding what may leave the queue after a conflict, an unsupported edit or an interrupted write. SpecProof attaches the exact evidence, keeps a correction history and can withdraw a revision. These controls could also benefit a deterministic extractor.

**What does the model contribute?**

The sequence models and span ranker propose candidates beyond explicit source rules. Against the narrow protected-only set, the complete checked policy gained 64 correct values without losing one. It still trailed the strongest title baseline substantially. This is insufficient evidence for a learned or generative accuracy advantage.

**Why can a correct quotation be wrong?**

A source may mention the printer rather than its cartridge, a historical value, a different variant or the style of a glass. Checking the characters alone will miss that. The context checks catch some of those errors and also reject some good information.

**Can you stop it right after a write?**

Yes. The guided stop kills the Omega worker after staging. Its replacement resumes from a durable checkpoint. Inspect both process IDs, staging attempts, journal and duplicate count. The argument applies to the private SQLite store, with no external inventory or storefront connector.

**Is the evaluation genuine?**

For the cartridge control, both the local SDK and hosted Turing Flash changed from 0 to 1. A provider lookup returned the matching trace ID. The evaluator can disagree on a rerun. A live local-only run does not contact that judge.

**What is independently verified?**

Readback checks the stored revision, exact source span and requested fields independently of rank. The hosted evaluator separately sees the listing and emitted values. Neither can prove that a supplier is truthful. A source-checked field can still disagree with a reference.

**What did you measure financially?**

No human time or savings were measured. Use the calculator to enter review minutes, volume and costs. It can produce a negative result. A reviewer should measure actual labor on their catalog before making a purchasing decision.

**Why do the video and the slides show different cartridge numbers?**

The local restart challenge corrects 832 to 1,885 pages. The separate hosted evaluation corrects 920 to 1,240 pages. [Compare the recorded jobs](EVIDENCE_INDEX.md) by trace ID and job ID. Repeating one control tests repeatability on that input only.

**What would fail a release check?**

Try changing “2-Pack” to “8 units” in just one place. A conflict should hold that item. A missing evaluation, failed readback or incomplete source quote should also keep it out of the ready feed. The full audit still shows the exception. The [matched comparisons](BENCHMARK_RESULTS.md) show how much coverage strict checks can cost.
