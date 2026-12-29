# Questions a skeptical judge should ask

The [evidence index](EVIDENCE_INDEX.md) maps the answers to saved runs, source files and individual decisions. Numeric comparisons refer to the primary natural listings unless stated otherwise.

## Value and differentiation

**1. Who would use this?** A catalog operator reviewing supplier data before a bulk import. They can trace why a field changed, hold a record and withdraw a local revision. We have measured field errors and recovery, with no merchant adoption or labor claim.

**2. Why use this over ordinary RAG?** Retrieval can return the right glassware listing and still support the wrong attribute. The extra work is binding a phrase to its item and property, testing a proposed replacement, and recording a verifiable outcome.

**3. Why not ask the same model again?** On 112 products, Qwen self-review reduced absent fills from 18 to 12 while reducing correct values from 250 to 212. This particular second pass was a poor trade. It does not prove all reflection methods fail.

**4. Why not just deploy an LLM judge?** A judge may identify a bad output but cannot supply a transaction guarantee. Here the policy needs source support before staging. A sampled judge grade can pass when a product is incomplete.

**5. How is this different from a regular extractor?** The application accepts an existing draft, exposes competing candidates, protects some earlier values, measures damage after corrections and persists a reviewable revision. The extraction tools alone do not complete that job.

**6. Why more than an observability dashboard?** A submitted listing triggers actual model and rule execution, a local write and independent readback. The dashboard also lets the operator withdraw the revision. See the [browser run](trust/docs/live-browser-test.json).

**7. What is novel?** The engineering contribution is a source-bound replacement policy paired with durable execution and a benchmark that measures lost correct answers. We do not claim invention of sequence tagging, RAG, workflow checkpoints or statistical testing.

## Results and validity

**8. Why did rules beat you?** Five regular office fields often have explicit title structure. Typed rules produced one fewer correct value but two fewer absent fills, leading 97.55% to 97.39% F1. Use those rules alone where that scope and cost fit.

**9. Why include generative AI at all?** The optional reviewer is a hypothesis about ambiguous fields. Removing it changed zero scored fields on both newer sets. On the historical data it changed 13, gaining eight correct values and losing two versus no advice. That is limited evidence. The live local path also uses trained models.

**10. Does a source match establish truth?** It establishes provenance. On WDC there were 2,013 emitted quotes, of which 105 differed from present labels and 32 filled absent ones. Semantic errors and overly strict normalization both matter.

**11. What counts as a hallucination?** We report a narrow proxy, a nonempty output for an absent label. We list wrong present values and omissions separately. Treating every disagreement as a fabricated fact would overstate what the labels establish.

**12. Could it win by abstaining?** No. A missing present label costs recall. Primary v2 found 280 of 292 and missed 12. All-field accuracy counts correct blanks, while F1 does not reward them. Both coverage and perfect-product rates are disclosed.

**13. Did you evaluate all fields?** We ran eighteen office fields and scored five with compatible references on the new sets. The historical dataset scores category-specific fields. The 8,345 decisions include unscored fields. The three studies have 6,265 scored fields altogether.

**14. How did you avoid leakage?** Training and WDC test IDs and clusters are disjoint. The newer development, calibration, natural and stress sets have separate IDs and titles. Model requests omit targets. The policy and references have recorded locks. Code-level similarities, public pretraining and author bias remain possible.

**15. Are all 354 products unseen?** No. We show a retrospective replay of previously evaluated WDC products. The 112 natural items were reserved for the locked evaluation. Future changes need a fresh blind set.

**16. Are the results statistically significant?** Versus raw Qwen the paired product-bootstrap F1 difference has a 95% interval of +9.42 to +16.80 points. The Holm-adjusted exact paired test for products with no absent fills gives p = 0.00947. The typed-rule F1 interval spans zero. These tests have different endpoints.

**17. Is the stress test representative?** It tests four controlled modifications on 48 other listings. It cannot estimate production frequency. Guarded rules, added after initial results, also achieved one absent fill. Their 92.79% F1 is close to v2 at 93.27%.

**18. What is the most important limitation?** The new references cover five fields using project-authored labels. Historical breadth comes with a recall cost. A new independent, double-reviewed merchant test matters more than another tuned replay.

**19. What if the reference is wrong?** Keep the primary result frozen and report a separate sensitivity analysis. Two singular “Page” expressions were missed. Correcting one natural label changes v2 from three to two absent fills and typed rules from one to zero.

**20. Is it a fair baseline comparison?** Inputs, targets and scoring match within a cohort. The tools and call budgets differ. Four Qwen-derived variants share calls. Ablations reuse recorded advice. The exploratory guarded control is identified explicitly. No inference-speed ratio is claimed.

## Correction and control

**21. How do you prevent correction regressions?** The selector checks independent support and rejects a weaker override. On 15624966 it kept SAS. In the historical no-lock comparison it gained 11 correct values and lost one. The lock retained an unsupported DG1TR on 8246134. This protection is fallible.

**22. Is the longer SAS proposal truly wrong?** The reference accepts SAS or Serial Attached SCSI. The combined phrase fails the exact-match rule. It may be semantically equivalent. Present this as a policy and scoring example, not an invented fact.

**23. How do you measure correction quality?** FI local equality checks require every changed field on a product to match a label or a correct blank. Against the ranker, 83/88, 34/40 and 52/136 changed products passed across the three sets. Unchanged products have no correction score.

**24. Can the source itself be wrong?** Yes. The system can flag some internal conflicts. Resolving a false authoritative document requires another trusted source or a person. External factual verification is beyond this trial.

**25. What happens with prompt injection?** Input validation, masking, constrained suggestions and independent selection limit what text can influence. The live browser test included markup and an instruction to output 9900 pages. It remained inert and returned 450. This is a test case, not a security guarantee.

## Autonomy and operations

**26. What is autonomous?** The workflow extracts, routes disputes, chooses or withholds values, stages a revision, retries interrupted work and verifies readback. A person supplies the job and controls any downstream publication. The agent is bounded to supported tools.

**27. Why Omega?** It executes tool dependencies and supplies resume checkpoints. Our supervisor persists the checkpoint and replaces a dead process. SQLite makes a repeated local write safe. Each layer has a distinct role.

**28. Why Future AGI?** TraceAI exposes the steps and repeated stage. The FI SDK measures reference checks. Turing Flash flagged the glassware error and graded a new recheck. Hosted scoring can be unavailable without invalidating local readback.

**29. What exactly did you kill?** The Node Omega worker. One test killed it during extraction, another before a checkpoint and another after commit. Each completed on a replacement process. Those tests do not cover simultaneous host and disk loss.

**30. Does this guarantee exactly once?** Only the observed local effect is deduplicated within a job and revision. A repeated external request can be charged twice. A new job key is another request. Read the [architecture](ARCHITECTURE.md) before attaching any external writer.

**31. What happens when a service fails?** An unconfirmed trace stays unconfirmed. A failed optional reviewer may fall back to local selection. A startup error or invalid local readback can fail the run. Check the actual state, resolve the cause and retry from the checkpoint.

**32. How much does it cost?** The primary selective path recorded 26 calls and 4,245 tokens versus 224 calls and 66,778 tokens in the full two-pass pipeline. Live hybrid includes a draft too. Local model inference is unmetered. Hardware, electricity and hosted billing are unknown.

**33. Will it finish in three minutes?** The recorded local task took 20.34 seconds. One cold hosted run took 508.18 seconds. Warm the local path, show the live timer and keep hosted evidence explicitly recorded. There is no time guarantee.

**34. Could this handle invoices or support tickets?** Only the workflow structure and audit approach are transferable in principle. New schemas, evidence rules, permission checks and evaluation sets are required. Only product claims were tested.

**35. Is the demo hard-coded?** Examples populate editable inputs. Recorded navigation opens saved decisions by ID. A historical sample is also selected for grading by ID. These identifiers do not select the answer for a new task. Change the listing, compare the source revision and inspect the ledger.

**35. Does SpecProof adapt to a brand-new catalog?** No native onboarding was demonstrated. A [frozen external test](transfer/README.md) required 40 manual category and field bindings. A dictionary built from external training data beat us by 27.31 F1 points.

**36. Did the LLM improve accuracy?** Selective advice changed no scored primary or stress fields. One external change turned a miss into a wrong answer. Local consensus is the practical demo default. We cannot attribute a measured extraction gain to Qwen.

**37. Is the file safe to send to a shop?** Only rows satisfying the configured release gate enter it. No direct publication occurs. An operator still owns semantic review, destination schema, data permissions and timing.
