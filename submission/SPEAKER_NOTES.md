# Speaker notes

[Slide PDF](SpecProof.pdf) · [Demo cues](../DEMO_SCRIPT.md) · [Source index](../EVIDENCE_INDEX.md)

## 1. SpecProof

Imagine maintaining the product feed for a small retailer. A single listing can turn into dozens of structured facts. SpecProof audits those facts before export. It keeps the original, shows its evidence and can resume after an interruption. We entered the real business problem and built for Track 1.

## 2. What flavor is a rocks glass?

Here is a real error from the first SpecProof pipeline. The glass is called Old Fashioned. A sequence model proposed part of its title as a flavor and our original pipeline accepted it. Raw Qwen left this field blank. The cost is a potential false catalog filter and a review task. We did not measure customer losses. See retrospective.fields.csv, product 10576019.

## 3. The cost of self-review

A retrieval step can deliver exactly the right listing and still leave the wrong field filled. The literal filter preserved all eighteen raw absent fills. A second Qwen pass removed six net but reduced correct values from 250 to 212. A judge can flag a mistake and a dashboard can show it. The business also needs a recoverable decision about what to export. See natural.scores.json.

## 4. When should an agent change a value?

Omega executes five tool steps. Python ranks literal spans with a trained sequence model, a learned ranker and field-specific rules. The system can request Qwen advice about disputed candidates. An independent policy weighs context, source trust and existing support. A local transaction stages a revision. The verifier reopens it, checks the schema, quote offsets and journal, and can hold an escalation. These checks cannot prove the supplier is right.

## 5. Omega resumed after a crash

The worker died between a committed write and its checkpoint. Omega resumed at stage in a new process. A stable revision key made the repeated effect safe. The hosted trace and Turing Flash score are from a public product run. Separately, we rechecked both versions of the glassware output with Future AGI. They scored zero and one. Hosted grading covers selected samples. The cohort metrics come from frozen references.

## 6. Typed rules narrowly led

The primary study scored five fields per product. SpecProof 2 matched 280 present fields and missed 12. Against raw Qwen it gained 35 and lost five. The paired bootstrap F1 difference was plus 9.42 to 16.80 percentage points. Against typed rules the interval spans zero, from minus 0.70 to plus 0.37. Removing selective model advice changed no scored field here. In the separate historical replay v2 lost 110 formerly correct v1 fields and gained nine.

## 7. A missing zero

In a real Qwen draft a missing zero changed the stock number. The selector restored the exact code in the title. For another product, 15624966, it kept SAS when a longer proposed replacement lacked stronger support. Both forms can be meaningful, but the longer form failed this exact-match reference. The lock also preserved an error on the primary test. Ask a judge to change a listing, interrupt the worker, and inspect the result.

## 8. The live challenge

The product supports catalog staging and an operator can withdraw an entire revision. Our next test would use independent human labels from a new merchant and measure operator review time and correction losses. Purchase orders and support records are possible extensions. Neither has been validated. The immediate test is a listing we have never seen.

## Reference points

- Slides 2 and 7 use WDC products 10576019 and 15624966 in the [field export](../v2/reports/retrospective.fields.csv) and a [separate operator run](../trust/docs/production-smoke.json).
- Slides 3 and 6 use [primary scores](../v2/reports/natural.scores.json) including the raw versus self-review count, typed baseline and ablations.
- Slide 4 follows [the implementation](../ARCHITECTURE.md). Slide 5 shows the [hosted trace](evidence/trace.json) and summarizes a [separate recheck](evidence/hosted.json). The closing invitation is demonstrated by the [captured job](evidence/demo-run.json).
