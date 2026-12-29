# Error analysis

[All 5,465 original field decisions](v2/reports/legacy-audit.csv) · [Signals and exceptions](v2/reports/legacy-audit.json) · [Restore the offline field explorer](QUICKSTART.md)

## Original failure inventory

The original 354 products have 2,309 present labels and 3,156 absent labels. Original SpecProof returned 1,977 matches, 3,100 correct blanks and 388 errors. Of these, 176 were misses, 156 were wrong values on present fields and 56 were fills against absent labels. The last group is the operational hallucination metric. An absent reference can also reflect incomplete annotation.

The audit attaches overlapping diagnostic flags. Counts below describe evidence for possible causes. They are not mutually exclusive root-cause assignments.

| Signal | Count | Interpretation and intervention |
|---|---:|---|
| Wrong or unlabelled fill with a quote | 212 | A literal verifier alone cannot catch these. Re-evaluate the entity, property and role of the quoted text. |
| No exact gold value in the recorded alternatives among misses | 155 | Candidate generation constrains recall. Add context-aware spans for product type, unit and identifier. |
| Gold candidate present but dropped among misses | 21 | Score, absence threshold or role veto needs inspection. Keep both candidate and decision history. |
| Boundary overlap with an accepted value | 115 | Aliases, punctuation, truncated names and appended text need different treatment. Keep exact scoring unchanged. |
| Measurement or count field | 137 | Resolve the quantity's unit and compare adjacent labels. |
| Same numeric digits as the reference | 13 | Check suffixes, precision and unit meaning before converting. |
| Value coincides with a different annotated property | 34 | Independently check which property owns the quote. |
| Multiple distinct sequence spans | 53 | Require a selector or an explicit conflict decision. |
| Item, seller or accessory context | 29 | A nearby named entity might be irrelevant. Isolate the clause and retain offsets. |
| Wrong prediction with rank support at least 0.8 | 52 | High rank score is insufficient for authorization. |
| Unsupported fill from a corrected or recovered field | 46 | Recheck any added content independently. 35 fills replaced a blank raw draft, six replaced a blank ranker field. |

Role self-review removed 312 correct raw Qwen claims. On 628 fields, the original rules were correct or correctly blank while self-review was wrong. Against the sequence model the corresponding count was 839. These are discordant fields, not net effects. The ranker's accepted predictions in the 0.4–0.5 support bin averaged 0.452 support and 0.638 empirical exactness across 58 observations. Estimates are conditional on selection. The underlying support is a ranking signal.

## All eight correct ranker claims lost by v1

The v1 policy awarded a matching DIRECT draft up to 0.19 extra support. It also excluded alternatives with estimated absence above 0.36 unless that same span received a direct endorsement. The first two cases illustrate promotion. The last six lost a usable candidate to the selection policy. The v2 column is from the actual retrospective run.

| Product | Field | Correct initial value | V1 outcome and evidence | V2 outcome |
|---|---|---|---|---|
| 17150080 | Product Type | Ethernet Server Adapter | Shorter Server Adapter promoted at 0.425 vs 0.5803 | Restored |
| 15624966 | Interface | SAS | Combined Serial Attached SCSI (SAS) at 0.9581 beat 0.9927. Reference allows separate aliases | Restored by lock |
| 8641667 | Depth | 16-1/2" | Absent estimate 0.361 narrowly crossed threshold | Withheld |
| 6192004 | Capacity | 2700W | 0.4093, reviewer marked OTHER_PROPERTY. Gold uses a power unit for capacity | Withheld |
| 3192513 | Length | 236" | 0.4218, OTHER_PROPERTY | Withheld |
| 11219961 | Page Yield | 333 | 0.3798. Title says 333 pages, description says approximately 298. Both accepted by reference | Escalated |
| 12262378 | Processor Type | P3 | 0.4465, OTHER_PROPERTY | Withheld |
| 4934275 | Length | 1000" | 0.4062, OTHER_PROPERTY | Withheld |

V2 restored two of these eight. It lost **69** correct ranker fields across the full historical set. A successful repair on a known case does not establish overall improvement.

## All six new unsupported additions versus the original ranker

The v1 role reviewer marked all six DIRECT. The fallback could promote a draft when no viable ranked candidate remained. V2 withheld all six, but introduced two other unsupported fills versus the ranker on WDC.

| SKU | Field and value | Evidence issue |
|---|---|---|
| 9667582 | Product Type · Proliant 8500 | Machine family appears in a hardware configuration. No product type is annotated. |
| 10243570 | Manufacturer · Intel | A Xeon processor is named within an option kit. Component attribution does not establish the kit manufacturer. |
| 9432188 | Product Type · DL585 | Platform identifier treated as a type. |
| 6937689 | Manufacturer · Intel | A second processor kit with the same ambiguous component role. |
| 13638666 | Length · 24" | The same 24" is the width. The ranker's absent estimate was 0.7566. |
| 15442973 | Product Type · AIT-3 | A generation designation was reused as a product type. |

## Hosted grounding failure

For WDC 10576019 a glassware title contained the exact text “Fashioned Anchor Fashioned”. The original pipeline assigned it to Flavor. The phrase is part of a glass style. The contextual gate now blocks a flavor attribution for glassware absent explicit flavor wording.

The [original-output recheck](v2/reports/original-recheck.json) returned **0.0** under Turing Flash, confirmed trace `a4d75a9c007d425ca91bf396110b7bf0`. The new output withheld Flavor and emitted S3500015, 6 each per case and 11 oz. Hosted grounding returned **1.0** in [the new run](v2/reports/retrospective.predictions.run.json), trace `2bc43580d6b842e4a90c97709575d7f1`. The whole output changed. A passing grounding result still allows omitted attributes and an exact-span discrepancy such as the reference “11 oz.” including a period. This single before-and-after demonstration cannot estimate the hosted pass rate.

## Open errors in v2

- Natural 2557317 assigned the 1,000-page yield to pack quantity. The numeric substring lacks its unit. Require field-specific adjacent context before accepting standalone numeric counts.
- Natural 8246134 retained DG1TR from the title under the evidence lock. The catalog model is WM2JC, absent from the source. A role check cannot resolve hidden metadata. Escalate uncertain code identity.
- Natural 7441869 returned 620 from “620 Page”. The frozen annotation omitted the singular form. Stress 4660138 also omitted “240 Page”, which v2 missed. The [same additional reference pass for all methods](v2/reports/sensitivity.json) reduces natural unsupported fills from three to two and adds a stress miss. It is a sensitivity check only.
- The incomplete Canon listing 7485136 contains “332 High-Yield”. The selector treated the product number as a page yield. Require a numeric page unit or a clear yield predicate.
- On stress cases, the untrusted-text mask sometimes removes genuine page information in the same sentence as the added distractor. Six page yields and five manufacturer stock numbers were missed. Narrow clause boundaries should precede any threshold relaxation.
- WDC 3571664 escalated equivalent “4/Pack” and “4 per pack”. The normalizer has incomplete alias coverage. By contrast, the 333 and 298 conflict above is genuine under a single-value schema. Record these two types of escalation separately in future adjudication.
- Historical recall is dominated by product type, with 100 misses and 28 differing values. Testing a category-specific span boundary model with protected ranker fallback is a higher priority than expanding review calls.

The results remain frozen. These diagnoses should be tested on another supplier before changing production thresholds.
