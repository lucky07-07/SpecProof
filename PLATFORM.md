# SpecProof · Trust workspace

**Every claim verified. Every correction accountable.**

SpecProof reviews structured product specifications against the original title and description. It keeps the draft, proposed replacement, source offsets, evidence checks and final decision together. It can withhold an unsupported claim or withdraw a product revision. The output is a private catalog export. No listing is published to a store.

[Operator guide](trust/docs/OPERATOR.md) · [API and deployment](trust/docs/DEPLOYMENT.md) · [Test results](trust/docs/VALIDATION.md) · [OpenAPI 3.1](trust/docs/openapi.json) · [Research](RESEARCH.md)

![Verification dashboard](trust/screens/overview.png)

## A real correction

On a live public glassware listing, Qwen returned S350015. The source title contains S3500015. The agent restored the missing digit, survived termination after staging, and obtained a 1.0 hosted grounding grade for the three emitted fields. The run was slow on a cold Windows system. [Review the timing and evidence](trust/docs/VALIDATION.md).

![Corrected manufacturer stock number](trust/screens/live-correction.png)

## Run locally

Use a trusted copy with the locked models and public benchmark data. Windows prerequisites are Python 3.13, Node 24 and npm. Run this in PowerShell from the SpecProof directory.

```powershell
.\Start-SpecProof.ps1
```

Open [the local console](http://127.0.0.1:8812/). The first launch installs missing dependencies, checks JavaScript syntax, generates the production assets and starts the SQLite-backed service. If a workstation policy blocks scripts, the [deployment guide](trust/docs/DEPLOYMENT.md) lists the underlying commands.

Desktop mode trusts the local workstation and issues sessions to direct loopback browser navigations. Keep that mode on a single-user computer. A separate authenticated server mode is available. Keep credentials and the state directory out of version control.

For optional hosted trace export and grading, place the two existing FI key files outside this project and run `.\Start-SpecProof.ps1 -Keys ..`. Enable the hosted option only for approved inputs. The local path needs no model API key. The optional hybrid path uses Ollama and the pinned Qwen model. There is no OpenAI API key requirement.

## First 30 seconds

1. Open **Overview**. The initial view is labeled Recorded. Check the number of unsupported drafts, then open a changed claim.
2. In **Claim inspector**, select the exact quote. Verify the field, source location, original value, proposed correction, confidence and lock decision.
3. Open **Playground**. Select **Hallucinated claim**, enable **Interrupt after staging**, then run verification. The defaults use the learned local path.

An interrupted workflow leaves its first commit in the staging database. The next worker reads the durable Omega checkpoint and validates the same revision. The recovery center exposes duplicate counts and the actual event sequence.

## What is measured

Recorded studies carry reference annotations. Live jobs carry source and readback checks. A successful source check cannot establish that a manufacturer's claim is physically true. The calibration curve covers five Office Products fields. Other scores are raw estimates. The experiments found no scored benefit from selective LLM votes on the two new narrow cohorts. Local consensus is the default. The research lab retains the strong rules comparison, regressions and reference limitations.

The original v1 [README](LEGACY_README.md) and original research engine remain available. The platform lives in [trust](trust/). This package is designed for a single workspace with one queue supervisor. Public multi-tenant deployment requires additional controls described in the deployment guide.
