# SpecProof demo

[Play the 2:52 narrated recording](submission/SpecProof.mp4) · [Captions](submission/SpecProof.srt) · [Slides](submission/SpecProof.pdf) · [Speaker notes](submission/SPEAKER_NOTES.md)

## Three minutes with Guided demo

Warm up once in advance. Open [Guided demo](http://127.0.0.1:8812/#guide) and return to step 1. The measured warmed run took 24.37 seconds. A cold run took 234.20 seconds. Installation and warm-up are outside the live slot.

| Time | Show and say |
|---|---|
| 0:00–0:20 | **What flavor is a rocks glass?** Read the highlighted phrase aloud. The first pipeline assigned it to Flavor. Raw Qwen left that field blank. This is a real pipeline error. |
| 0:20–0:40 | **Two decisions** shows an omitted zero in a different Qwen run and a proposed expansion of SAS that would lose an exact match. A longer value can be worse. |
| 0:40–1:00 | **Future AGI** shows the recorded Turing Flash grade change from 0 to 1. Expand the separate hosted workflow trace. Grounding only checks emitted claims. |
| 1:00–1:30 | **Live catalog** lets a judge replace the yield, color and draft or type a new listing. Keep the automatic interruption for a guaranteed stop after the write. For a surprise stop, disable it and let the judge click Interrupt worker once during execution. |
| 1:30–2:15 | Follow actual stages. Expand the checkpoint history, read the process IDs, check the duplicate count and show the reason for each hold. Changed inputs may produce different outcomes. |
| 2:15–2:40 | Download the ready catalog. Compare the reported yield and pack count to the input. If every record is held, inspect why and show the full audit. Never substitute a prior download. |
| 2:40–3:00 | Open the calculator with the judge’s assumptions or Research lab. Acknowledge the rules win. Close on the evidence, crash recovery and clean handoff. |

If latency exceeds the slot, show [the two recorded executions](submission/evidence/guided.json) explicitly as recordings and keep the live job visible. See [the timed fallback video](submission/SpecProof.mp4) for the earlier interface.

## Alternative Playground setup

Start [the local workspace](QUICKSTART.md), run one disposable listing and leave it warm. Open Playground, the [offline hosted trace](submission/PROOF.html) and Research lab. Use local consensus for a timed judge run. The video uses speech synthesis, screen captures and a real-time run from 0:53 to 1:14. The synthetic draft errors were supplied by the operator. The glassware and stock-number failures came from recorded model outputs.

## Alternative three-minute walkthrough

| Time | Show | Say or do |
|---|---|---|
| 0:00–0:20 | Recorded → Future AGI → Open historical grounding failure → Compare corrected claim | “What flavor is this glass?” Point out the highlighted words and the SpecProof 1 line. Raw Qwen left Flavor blank |
| 0:20–0:45 | [Stock number](trust/screens/live-correction.png), then Playground | A real missing digit could identify the wrong product. Invite a judge to supply a new listing or change the title, description and JSON claims |
| 0:45–1:25 | Local consensus and Agent monitor | Enable Interrupt after staging, or invite a manual stop while the worker is running. Click Run verification. Show actual events and wait for the result. Inspect the quote. If the input conflicts, explain why the field was withheld |
| 1:25–1:50 | Playground → Protected correction → Correction history | “SAS had independent support. The longer proposal failed the replacement rule.” Mention the exact-match convention and the lock's known counterexample |
| 1:50–2:15 | Select the live job in Recovery. Open the saved [API trace](submission/PROOF.html) | Compare process IDs and one committed record. Identify the separate hosted run and both stage spans. Show both evaluation scores |
| 2:15–2:40 | Research lab → Natural listings → Typed rules | Show 18, 3 and 1 absent fills for raw Qwen, v2 and typed rules. Point out the 12 missed values. Explain why the 354 historical products stay separate |
| 2:40–3:00 | Completed run → Claim inspector → Source-checked JSON and Audit JSON | “You can trace the source and challenge any change. We want to measure operator review time on a new merchant feed.” |

If the task is still running, show the pending state and open the labeled saved evidence. Never describe a saved run as the judge's task. Return to the actual outcome. If the service failed, show its failure and retry control. If no network is available, the saved receipt remains a historical record only.

## 60-second pitch

What flavor is a rocks glass? Our first extractor answered with three words copied perfectly from the title. A retailer could have imported that mistake as a real product filter.

SpecProof checks which item and property each phrase describes. It can restore a missing digit, leave a field blank or reject a correction that threatens a supported value. Give it a new listing and stop it halfway. Omega can resume the work and verify what reached the database. Future AGI shows the steps and the evaluation that exposed the original failure.

On 112 listings we reduced fills on absent fields from eighteen to three versus raw Qwen. Typed rules got one. That is why we show every baseline and every loss. A catalog operator can inspect the evidence before using a single field.

## Five-minute technical walkthrough

**0:00–0:45 · Trace the bad field.** Open the glassware example. Show the category, the title offset, the original version's field and the reference. Contrast the grade on emitted claims with the missed brand and punctuation difference. A real quote can fail a property test.

**0:45–1:35 · Submit an unseen task.** Paste a de-identified office supply or another supported category. Have a judge choose the wrong claim and introduce a conflict. Show the exact selected fields. Run local mode or disclose the extra Qwen call in hybrid. The submitted claim is compared against independent selection. The selector does not use the answer key.

**1:35–2:25 · Break the workflow.** Interrupt the worker during a batch. Point to the persisted input, last completed tool, restart and verification. If it restarted from input, explain why. Use the [recorded post-commit interruption](submission/evidence/demo-run.json) for the hardest point. The second stage attempt uses the same job and product revision. External calls may repeat.

**2:25–3:15 · Defend a correction.** In Claim inspector compare the proposal, ranker, trusted offsets and final selection. Show the SAS example and the counterexample on SKU 8246134. The comparison between a submitted draft and final output differs from the regression test against the ranker.

**3:15–4:10 · Prove the instrumentation.** In [the saved API view](submission/PROOF.html) show the two stage spans and trace ID. Point out the separate Turing Flash recheck. The FI local equality check found every changed field correct on 83 of 88 changed primary products. A passing grounding result says nothing about the fields omitted.

**4:10–5:00 · Interpret the results.** Compare raw Qwen, typed rules, no model and the hybrid. Translate the primary comparison as 35 correct values gained and five lost. Show the historical loss against v1 and acknowledge the need for independent merchant labels. Finish by offering both exports to the judge.

## Recording storyboard and exact narration

### 0:00–0:10 · Why does a glass have a flavor?

Show [the captured screen](trust/screens/flavor.png).

What flavor is a rocks glass? Our first catalog system answered that question. It copied three words straight from the product title.

### 0:10–0:20 · Recorded error in SpecProof 1

Show [the captured screen](trust/screens/flavor-detail.png).

Fashioned Anchor Fashioned. Every word was real. The relationship between those words and the flavor field was invented. Raw Qwen left it blank.

### 0:20–0:31 · A quoted claim can still be wrong

Show [the captured screen](trust/screens/hosted-failure.png).

If a retailer imports the field, shoppers could get a meaningless flavor filter. A search for the exact phrase would confirm all three words.

### 0:31–0:43 · A separate Qwen draft lost a zero

Show [the captured screen](trust/screens/live-correction.png).

Here is another problem on the same glass. A new Qwen draft dropped a zero from the stock number. SpecProof recovered the exact code in the title.

### 0:43–0:53 · New local task with three supplied errors

Show [the captured screen](trust/screens/entry.png).

Now we will check a new listing. I supplied a wrong color, a wrong pack count, and a printer number disguised as page yield.

### 0:53–1:14 · Live capture • Omega worker interruption

Use the real-time recording of [this local run](submission/evidence/demo-run.json).

This is a real local run. The agent finds candidate phrases, checks what each one describes, and decides what to keep. In this mode it uses learned extraction and rules. We asked it to stop the Omega worker just after the database write. Watch for the restart.

### 1:14–1:25 · Three submitted claims corrected

Show [the captured screen](trust/screens/demo-output.png).

The saved record says magenta, four pack, and seventeen hundred twenty pages. The stock number stays blank. The compatible printer model belongs to a different item.

### 1:25–1:34 · Source checks have limits

Show [the captured screen](trust/screens/demo-evidence.png).

Open any decision to see the draft and the highlighted evidence. Without independent labels we cannot call this an accuracy score.

### 1:34–1:48 · Recorded decision • Protecting an existing value

Show [the captured screen](trust/screens/protected-detail.png).

Sometimes the safest correction is no change. On this drive, the agent kept S A S. The longer replacement lacked stronger evidence and would have failed the exact match test. The lock can also preserve mistakes.

### 1:48–1:58 · One staged record after a restart

Show [the captured screen](trust/screens/demo-recovery.png).

Back in the live job, two different process identifiers show the interruption and restart. The agent repeated the stage step and saved one record.

### 1:58–2:13 · Future AGI • Saved trace and hosted evaluations

Show [the captured screen](trust/screens/receipt.png).

Here is a separate hosted trace from the glassware run. You can see both stage attempts. We also sent both versions to Future A G I for a fresh grounding check. The original scored zero. The revised output scored one.

### 2:13–2:25 · 112 natural listings • Five scored fields

Show [the captured screen](trust/screens/overview.png).

On a hundred and twelve natural listings, raw Qwen filled eighteen fields marked absent. SpecProof filled three and increased correct values from two hundred fifty to two hundred eighty.

### 2:25–2:39 · Typed rules led by 0.16 F1 points

Show [the captured screen](trust/screens/natural-lab.png).

Typed rules narrowly won on F one. Selective model advice changed no scored field here. On a separate historical test, the new policy reduced unsupported claims but lost correct information. Those losses matter.

### 2:39–2:52 · Test the agent on your own listing

Show [the captured screen](trust/screens/playground.png).

Give SpecProof a listing it has never seen. Interrupt it and inspect its work. Today it stages catalog records. Next we want to measure review time with a new merchant.
