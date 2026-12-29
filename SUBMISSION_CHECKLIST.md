# Submission checklist and compliance matrix

Reviewed on 30 December 2026 against the [official event and FAQ](https://spaces.geekroom.co.in/hackathons/future-agi-hacks), the [nine-page participant guide](https://spaces.geekroom.co.in/images/programs/future-agi-hacks/participant-guide.pdf) and [Spaces dashboard](https://spaces.geekroom.co.in/dashboard). The signed-in form is unavailable to public inspection. The guide takes precedence over informal drafts for this preparation. The FAQ requires Future AGI use, while the guide describes additional bonus evidence. Plan for both.

| Official item | Readiness | Where to check |
|---|---|---|
| Global online entry, solo or up to four, registration by **31 Dec 2026 at 11:59 PM IST** | Owner action | Confirm registration and actual team in Spaces |
| Choose one problem and track | Prepared | Problem 01, manual catalog entry and review. Track 01, agent for a real job. See [entry](HACKATHON_SUBMISSION.md) |
| Build starts 15 Dec, disclose anything built earlier | Pending declaration | Confirm reuse accurately before submission. [Attribution](ATTRIBUTION.md) lists external dependencies |
| Track 1 uses Omega | Implemented | [Actual runner](specproof/omega.mjs) and [workflow logs](submission/evidence/demo-run.json) |
| New live task, interrupted halfway, finishes | Tested locally | [Operator guide](QUICKSTART.md), [recovery screenshot](trust/screens/demo-recovery.png). Invite an unseen listing at judging |
| Use Future AGI for evaluation, guarding or observation | Implemented | [SDK adapter](v2/observe.py), [trace](submission/evidence/trace.json), [hosted grades](submission/evidence/hosted.json) |
| Unseen trials and no hard-coded answers | Reviewed | Example buttons supply editable inputs. The evaluator selects a historical sample by ID. The selector operates on evidence. See [audit](AUDIT.md) |
| Public GitHub repo, clear README, setup another team can use | <https://github.com/lucky07-07/SpecProof> | [README](README.md), [startup](QUICKSTART.md), [portable replay](submission/evidence/portable.json). Publish only the reviewed release tree |
| Working demo video up to three minutes | Prepared | [172-second MP4](submission/SpecProof.mp4) and [captions](submission/SpecProof.srt). Confirm the actual upload or link opens anonymously |
| Problem solved, stack and paragraph on limiting hallucination | Prepared | [Form copy](HACKATHON_SUBMISSION.md) |
| Bonus screenshots, step-by-step run, test scores and one evaluation-driven fix | Prepared | [Trace and grades](trust/screens/receipt.png), [original failure](trust/screens/hosted-failure.png), [scored set](v2/reports/natural.fi.json), [fix](trust/screens/flavor.png). Images are SpecProof views of actual SDK/API results. Capture the provider console too if the portal explicitly requests it |
| Submit via dashboard by **7 Jan 2027 at 11:59 PM IST** | Owner action | Confirm actual form limits, fill links and disclosure, submit once authorized and retain receipt |
| Round 1 on 9–10 Jan, final on 16 Jan | Prepare | Rehearse a cold start and a warm run. Bring the frozen fallback evidence |

## Official judging criteria

The guide's page 8 assigns four equal weights and lists a bonus. The track prize has its own live test. These are organizer weights, not a forecast of points.

| Criterion | Weight | What to demonstrate |
|---|---:|---|
| Problem and value | 25% | Show how a false catalog filter or wrong item identifier arises. Avoid invented cost figures |
| Working live | 25% | Use a judge's listing, show interruption and inspect the completed row |
| Hallucination control | 25% | Show the glassware mistake, the rejected replacement, abstentions and regression counts |
| Agent design | 25% | Identify what Omega controls, how the policy chooses evidence and when an operator intervenes |
| Future AGI tracing and evaluations shown during the demo | +10 | Open the hosted spans, local tests, paired grade and fix |

One project may receive one prize. The event lists $500 per track, $1,500 overall and $1,000 runner-up. No placement is assumed.

## Before sending

- [ ] Confirm registration, team details and pre-event history. Retain genuine commit history where available. Never reconstruct fictitious progress.
- [x] MIT approved for original code. See [rights and dependencies](ATTRIBUTION.md) for dataset restrictions.
- [ ] Rehearse on the judging machine with [quickstart](QUICKSTART.md).
- [x] Supply GitHub repository and video URLs. The local demo uses loopback. No public application host is claimed.
- [ ] Check dashboard-specific attestations, file restrictions and anonymous access to shared assets. Save the submission confirmation.

Registration and actual submission must be confirmed in Spaces. The repository and release are separate from the organizer’s portal.
