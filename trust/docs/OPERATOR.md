# Operator guide

[Start the workspace](../../PLATFORM.md) · [Deployment](DEPLOYMENT.md) · [Benchmarks](../../BENCHMARK_RESULTS.md)

## Three-minute demonstration

**0:00 to 0:35 · Show the error.** Open Future AGI in Recorded mode and choose **Open historical grounding failure**. The historical WDC glassware record contains the phrase “Fashioned Anchor Fashioned”. The original output assigned the phrase to Flavor. The hosted recheck scored it 0. Open the corrected field and inspect the source and non-food veto. The revised product received 1 on the hosted grounding sample. Compare the missing fields as well.

**0:35 to 1:15 · Introduce a new failure.** Go to Playground. Choose the Hallucinated claim example. Let a judge edit the title, supply a different color and change the JSON draft to another unsupported color. Choose the relevant fields. Preview the learned span baseline. Select Local for a reproducible low-latency run. Turn on **Interrupt after staging** and submit. The alternate Hybrid path needs a local model and can take longer on a cold workstation.

**1:15 to 2:10 · Show actual recovery.** Open Agent monitor. Expand a recorded step to see the timestamp and raw event. The worker stops after writing the stage transaction, before its acknowledgement. A replacement reopens the checkpoint. Look for a new PID, a repeated stage step, zero duplicate rows and a verified output. A judge can also use **Interrupt worker** on a running task. An interruption before the first checkpoint restarts from input.

**2:10 to 3:00 · Prove the correction.** Open the output and compare the submitted draft, selected value and highlighted quote. Export source-checked JSON and audit JSON. Show Future AGI local checks. A hosted result appears only for an opted-in request with a returned score. End in the Research lab and compare the strongest rules control, both SpecProof versions and the no-Qwen ablation. Time budgets are presentation targets. Slow storage, model startup and hosted requests can exceed them. If the model or network is unavailable, select Recorded explicitly.

## Six scenarios

| Playground option | What to investigate |
|---|---|
| Straightforward | Check brand, variant, pack and page yield. Compare the learned preview with independent field selection. |
| Missing details | Inspect the withheld values and verify no source is invented. |
| Conflicting counts | Title and description assert incompatible quantities. Review both candidates and the held field. |
| Hallucinated claim | The supplied JSON contains claims absent from the title and description. Check the actual before/after result. |
| Protected correction | Opens a real recorded WDC Interface decision. The selector rejected a proposed change to an independently supported span. |
| Interrupted workflow | Enables real worker termination at the staging boundary. Review the recovery events and exported result. |

Example input values are editable scenarios. Live output is calculated for the submitted input. The regression example is a link into a historical run.

## Inputs

- Paste a title and optional description. For a UTF-8 text file, use the first line as title and the remaining lines as description.
- For a JSON batch, upload an array of 1–25 product objects. Download a valid example in Playground. File size is limited to 200 KiB in the browser and 256 KiB per JSON request on the server. Files are decoded locally. The API receives validated JSON, never a filename to open.
- Choose supported fields per category. The current domain adapter supports Office Products, Computers And Accessories, Grocery And Gourmet Food, Jewelry, and Home And Garden. Free-form new fields require an extractor and validation evidence. No accuracy is represented for additional domains.
- Existing claims can be strings or null, keyed by selected fields. A submitted value replaces the comparison draft for that field. The independent engine reads only the product source. The audit retains both baseline values and the comparison.
- Keep sensitive supplier text and internal identifiers out of shared tests. Hosted evaluation sends trace metadata and the first product with its emitted values to Future AGI. Credentials are configured on the server.

## How to read the dashboard

The active run determines the dataset, model and execution date. Date filters use UTC. Timestamps in the header use the browser timezone. The execution timeline shows UTC. Status and text filters narrow the claim population. Usage includes all calls for matching products. Wall time is for the complete job.

A verified recorded field passed source checks and matched the frozen annotation. Correct blanks count toward recorded field accuracy. Live accuracy is unavailable without reference labels. The local verification gate certifies attribution under the current checks. It cannot guarantee truth. In Recorded mode the unsupported draft metric counts raw Qwen values on absent reference fields. In Live mode it counts comparison drafts lacking a trusted quote. A quoted value with the wrong role can still require review. Recorded successful corrections go from a wrong draft to a correct value or appropriate blank. Live changes are reported as verified changes only.

Confidence comes from a calibrated model for five Office Products fields and raw scores elsewhere. A high score can be wrong. Open a claim to see offset ranges, extractor support, candidate vetoes, prior and proposed values, lock decision and transaction journal. Selecting a quote jumps to the actual source substring.

## Interruption, recovery and withdrawal

A stop request is asynchronous. A completed workflow cannot be interrupted. An unfinished worker can stop after the request. The event list distinguishes a requested interruption from an observed process death. The supervisor automatically retries worker exits up to its limit. A failed job can be retried after fixing a dependency. Repeating the same API request with its original idempotency key retrieves the existing job.

Withdrawing a live product requires a reason and a separate confirmation. It appends a compensating journal entry and excludes the entire revision from active exports. The original evidence remains in the audit. A withdrawn revision cannot be reactivated. Submit a new run to create a new revision. A negative hosted sample also holds the entire product in the verified export. Failed or unavailable optional hosted evaluations carry no fabricated score. Local verification remains the primary gate.

## Screenshots

[Light dashboard](../screens/overview.png) · [Dark dashboard](../screens/dark.png) · [Mobile](../screens/mobile.png) · [Playground](../screens/playground.png) · [Inspector](../screens/evidence.png) · [Agent monitor](../screens/monitor.png) · [Future AGI](../screens/evaluations.png) · [Research lab](../screens/lab.png)

## Catalog review and handoff

Open Guided demo. Steps one to three read saved experimental decisions, a separate stock-number run, two hosted grades and the saved Omega trace. Step four accepts new supplier data. You can remove the two additional test rows or edit them. Every requested field is required in this feed. The example uses an existing Office Products profile. Use Playground for other supported profiles.

- `GET /api/runs/{job}/catalog` returns a summary of live checks, source spans, ready rows and hold reasons. It reopens the journal. Missing fields, conflicts, withdrawals and failed checks block the affected row. When hosted grading was selected, even unsampled items are held without a measured pass.
- `GET /api/runs/{job}/feed` returns only active, complete records, with source and commit identities. It refuses an incomplete job, an empty selection or a recorded dataset. The general source-checked export can contain partial records. Use the feed for a handoff. Neither endpoint writes to an external store.
- The feed is a point-in-time export. A subsequent withdrawal affects future requests. It cannot recall a downloaded file. Recheck the latest revision before importing it downstream.
- A supported span can still be semantically wrong. Product categories, required fields and the merchant's destination schema must be agreed before real publishing. Treat field association labels as review signals. The impact calculator uses only your inputs, evaluated locally, with no currency conversion.
