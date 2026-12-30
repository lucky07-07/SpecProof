# What flavor is a rocks glass?

**The quotation was real. The relationship was wrong.**

[Watch the narrated demo](submission/SpecProof.mp4) · [Captions](submission/SpecProof.srt) · [Filmed job](submission/evidence/film.json)

## Three-minute judging sequence

1. **0:00–0:25** · Open Guided demo. The original extractor filled Flavor from the glass title. Expand the source. The raw Qwen draft was blank on that field. This is recorded evidence.
2. **0:25–0:48** · Open Two decisions. A separate Qwen run dropped a zero in S3500015. The title restores it. A historical drive example keeps SAS when a longer expansion fails the exact reference.
3. **0:48–1:15** · Open Future AGI. Distinguish the glass recheck from the separate hosted cartridge control. Open its trace receipt. Read the two evaluator explanations. A passing grade assesses the claims supplied, without proving completeness.
4. **1:15–2:20** · Choose Live catalog. Let a judge change the supplier text. Keep both challenge cases and the stop option enabled. Start verification. Watch the recorded events as Omega writes, dies before acknowledgement and resumes. A change may produce a different outcome.
5. **2:20–2:45** · Inspect claims, review holds and download the complete records. The filmed entry changed the yield to 1,885 pages. Only its complete row passed. Check the restarted worker IDs and duplicate counter in the audit.
6. **2:45–3:00** · Open Research lab. Separate 97.39% F1 on natural listings from the 38-to-1 reduction in absent fills on stress cases. Show the frozen title-rule win, the replay and the cost in coverage. End on what the reviewer can inspect.

Allow for variable startup and queue time. Preinstall and start the service before judging. The narrated video cuts waits from a 379.14-second queued run. An earlier browser rehearsal took 14.65 seconds for its job. The captioned film combines the original local challenge with the current Research lab. There is no three-minute runtime guarantee. If a run is still processing, inspect the saved evidence and return to the live monitor. Never present a recording as a new result.

## Recreate the recording

A separate Windows machine needs Chrome, FFmpeg with libass, Poppler's `pdftoppm`, Windows speech synthesis and the browser dependencies in [Quickstart](QUICKSTART.md). Start the desktop app and set SP_URL to its exact origin. Use a dedicated state directory with synthetic inputs. Capture creates a fresh live job and verifies the download.

```powershell
$env:SP_URL='http://127.0.0.1:8812'
node submission/capture.mjs
powershell -NoProfile -ExecutionPolicy Bypass -File submission/narrate.ps1
.\.venv\Scripts\python.exe -m submission.render
```

The 2:34 film combines real UI captures, the released slides, synthetic narration and captions. The local job, hosted control and benchmarks are separate. The edit shortens waits. The slide with the evaluator quotation uses the presentation receipt. The next screen shows all three receipts for that same input. The final download belongs to the filmed local run. Check elapsed time, worker IDs, outcomes and receipt against a new capture before reusing the narration or slide illustrations.
