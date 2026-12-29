# Validation record

See the [submission audit](../../AUDIT.md) for the final rerun, including a separate cold run of 82.30 seconds and the extra export-lineage test.

## Live production check

On public WDC item 10576019, the new Qwen run dropped a zero in the manufacturer stock number, producing S350015. The verified output selected S3500015 at title offsets [15, 23). It emitted only the stock number, pack description and size. No Flavor was proposed in this new draft. That older failure belongs to the recorded historical comparison.

The run made one Qwen draft call and one selective review call. The actual Omega worker was killed after staging and a new worker resumed. No duplicate product was staged. Hosted grounding scored 1.0 and the service confirmed trace `c0a9a8842a9340e796520f44ba5d4861`. The single-product score applies only to claims that were emitted. It says nothing about recall.

The cold run took **508.18 seconds** on Windows under concurrent workload. Dependency initialization took about 204 seconds. Starting the first Omega process and restarting the second consumed about 270 seconds combined. This is a material latency limitation. Use warm local execution for a timed presentation. A hosted run can exceed the presentation window.

[Audit JSON](production-smoke.json) · [Corrected source evidence](../screens/live-correction.png) · [Hosted grade](../screens/live-evaluation.png)

The host browser check in `tests/inspect-live.mjs` targets the specific production job retained on the originating workstation. A portable release includes its exported audit and screenshots without the operator database. The independent browser journeys below generate their own test data.

## Executed checks

| Check | Observed result |
|---|---|
| Original unit suite | 7 passed |
| Evidence consensus suite | 14 passed |
| Trust service, domain and API contracts | 12 passed |
| Independent research verification | 418 legacy hashes matched. 514 products replayed, 8,345 decisions and 2,481 quotations checked. No duplicate staged records. |
| [Desktop and mobile browser tests](browser-test.json) | All eight views, theme, filter, pagination, empty results, evidence navigation, recorded regression, file validation and baseline preview passed. |
| [Accessibility](accessibility.json) | 16 desktop route/theme combinations tested with axe-core. Zero reported violations on the selected WCAG A/AA rules. Skip navigation and dialog opening and dismissal tested by keyboard. |
| [Live browser journey](live-browser-test.json) | One product completed with a real post-commit Omega interruption. Interrupted and resumed events were present. Zero duplicate rows. Downloads, inert markup, color correction and compensating withdrawal passed. |
| [Manual interruption through API](operator-interrupt.json) | An early worker stop restarted from input. All six submitted products reached readback with zero duplicates. |
| [Hosted integration](hosted-smoke.json) | One public catalog listing sent for a real Qwen draft. Turing Flash scored the emitted product 1.0. The trace receipt was confirmed. The recorded natural-study trace was also rechecked through the backend. |
| Docker smoke | A non-root Linux container with networking disabled rejected anonymous access, served 112 recorded natural products and accepted a new listing. Repeated submission returned the same job. It resumed after an actual stage interruption with one staged product, Cyan selected, the conflicting pack count withheld, page yield 2,100 and a three-entry journal. |

The tests cover a workstation deployment and a local single-workspace container. They do not constitute penetration testing, a complete accessibility audit, a load test, guaranteed uptime or formal evidence of zero semantic errors. The automated accessibility script injects its local test library using a browser-only CSP override. Normal navigation and live tests keep the application's security policy enabled.

### Timing and limitations

The warm Windows local browser test with interruption took 7.22 seconds from job creation to completion. Another interrupted local API test took 15.26 seconds. The initial Windows hosted QA run took 296.63 seconds including cold dependency startup, model inference, hosted grading and two Omega processes. Timing is workload-dependent. A production browser preview run timed out while building the Docker image and running other tests concurrently. It passed after resource contention subsided. Initialization is an explicit phase. Warm the local engine before a timed demonstration and retain the clearly labeled recorded fallback.

A warm process is shared between local jobs. Hosted jobs use a separate worker to avoid cross-mode trace or credential leakage. A replacement worker can take substantially longer on Windows. In the restricted development sandbox an upstream local FI SDK evaluation could terminate the interpreter abnormally on shutdown. The standalone, browser and container tests ran in normal host or container processes.

### Reproduction

Run these from the project root. Use a separate test state directory. The live UI test intentionally creates a withdrawal for a disposable test product. Accessibility runs in Chrome with the local axe package. The test-only dev dependency uses its own npm lock.

```powershell
$py = (Resolve-Path .\.venv\Scripts\python.exe).Path
& $py -m unittest discover -s tests -v
& $py -m unittest v2.test_reliability -v
& $py -m unittest discover -s trust/tests -v
& $py -m v2.check --portable
npm ci --prefix trust/tests --ignore-scripts
.\Start-SpecProof.ps1 -Port 8814 -State trust/state/qa
```

In another PowerShell in the project directory, run the browser tests.

```powershell
node trust/tests/browser.mjs
node trust/tests/live.mjs
node trust/tests/accessibility.mjs
```

A separate Docker test exercises strict server authentication and requires no model or hosted access.

```powershell
docker build -f trust/Dockerfile -t specproof-trust:local .
Get-Content -Raw trust/tests/container.py | docker run --rm --init --network none -i specproof-trust:local python -
```

The complete study uses [its own protocol](../../EXPERIMENTS.md). Research claims and operating smoke tests have separate denominators. New sample inputs never contribute to benchmark scores.
