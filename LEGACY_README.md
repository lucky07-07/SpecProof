# SpecProof

[Read the 354-product test report](RESULTS.md) · [Inspect the field comparisons](results/fields.csv) · [Review the experiment protocol](PROTOCOL.md)

A catalog operator supplies a title and description. SpecProof drafts structured specifications, challenges each attribution, compares alternative source passages and saves a reviewed catalog in a private SQLite staging database. Every emitted value can be opened at its original character offsets. Nothing is published to a storefront.

## Reproduce on Windows

Use Python 3.13, Node 24, npm, Ollama and the Qwen3 model below. The Python lock was tested on Windows x64. Use an empty checkout for a new experiment. The first score report is protected from accidental overwrite.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --no-deps -r requirements-lock.txt
.\.venv\Scripts\python.exe -m pip check
npm ci --ignore-scripts
ollama pull qwen3:4b-instruct-2507-q4_K_M
.\.venv\Scripts\python.exe -m specproof.data --large
.\.venv\Scripts\python.exe -m specproof.extractor
.\.venv\Scripts\python.exe -m specproof.crossfit
.\.venv\Scripts\python.exe -m specproof.rank
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m specproof.server
```

Open [the local dashboard](http://127.0.0.1:8796/). The server launches a private Ollama process. Training writes local CRF and ranking models. Only load the model files you trained yourself. Python's joblib format is executable. Keep the project on a trusted machine. Input, records and model responses are stored unencrypted locally. Use public or de-identified inputs.

## Future AGI

Local mode runs Omega, FI local equals checks, TraceAI spans and Ollama with no model API key. To enable hosted trace export and Turing evaluations, set FI_API_KEY and FI_SECRET_KEY in your shell or keep their raw values in separate apikey.env and secretkey.env files outside the checkout. From this workspace the key directory is the parent folder.

```powershell
.\.venv\Scripts\python.exe -m specproof.server --hosted --keys ..
```

With hosted evaluation enabled the UI asks before sharing the first source and approved values per category. The trace instrumentation records IDs, counts, model latency and outcomes. A readback receipt requires the trace identifier to match. A disabled, failed or missing score is a separate status. The public training probe can be run with `python -m specproof.check --hosted --keys-parent` from the activated environment. Keep the two key files out of source control and never use production personal data in product IDs.

## Three-minute walkthrough

1. Start the server before the presentation and run one training example to warm local inference. A cold start may be slow.
2. Give a judge a blank form. Have them enter an unfamiliar SKU and description in one of five categories, including an unrelated retailer name or a conflicting specification. They can also import an array of 1 to 25 products. Each JSON record needs a unique string id, category, input_title and optional input_description.
3. Start the review and stop the Omega worker after extraction begins. Watch the actual process ID change. The supervisor reopens a durable checkpoint and reuses completed tool effects. Completed work is keyed by job, product and immutable source digest. Resubmitting the same SKU as a new job creates a separate revision.
4. Open a changed field. Inspect the proposal, reviewer decision, source excerpt and alternative values. Export JSON and compare the field values to the stored result. Readback verifies that staging preserved the selected fields. It cannot establish physical truth.
5. Open Benchmark. Compare unsupported additions and exact recall together, including individual dropped fields. Avoid claiming every wrong field was fixed.

For a repeatable offline interruption check use `python -m specproof.demo`. It uses the archived 15 training drafts in data/pilot.jsonl and kills a real Omega process after committing the staging rows before acknowledging the step. The live dashboard runs new model calls. Headless Chrome tests use `node tests/live.mjs --kill` or add `--share-public` on a hosted server to evaluate one public training example.

## Full experiment

After training and with enough GPU memory available, run these commands with the environment activated.

```powershell
python -m specproof.inference
python -m specproof.benchmark --kill --hosted --keys-parent
```

Omit the last two hosted flags for a local comparison. Keep the first results archive separate when repeating. Move an existing results directory aside before starting a new scored run. Inference uses three concurrent requests and caches records by content, model and inference code. Invalid model responses get one retry and then abstain. Do not edit prompts or code mid-run.

The benchmark runs the identical cached Qwen proposals and reviews through Omega. It performs actual extraction, reranking, repair, staging, restart and readback. Only the live path calls Ollama inside Omega. The benchmark records real generation latency separately. The scorer opens test labels after sealing all decisions. See [protocol](PROTOCOL.md) for outcome definitions.

Results contain raw outputs, decision evidence, CSV field diffs, paired confidence intervals, FI local evaluation records, the Omega process history and trace receipts. The local FI equals check for missing-field additions tests whether the list of filled absent fields is empty. A separate equals check compares saved and read-back values. Hosted groundedness is a sampled diagnostic and does not set benchmark scores.

## Evidence and limits

[WDC-PAVE](https://webdatacommons.org/structureddata/wdc-pave/) provides the [all-attribute files](https://github.com/wbsg-uni-mannheim/wdc-pave/tree/main/data/processed_datasets/wdc_with_all_attributes). Its annotations describe the supplied text. Different valid units or spans may fail exact scoring. This is a public held-out extraction test. Pretraining exposure cannot be ruled out. The original source domains retain their rights. Check dataset terms before redistributing excerpts.

The sequence model tags title and description tokens separately. Three out-of-fold training passes teach a tree ensemble to rank those spans against dictionary and format candidates. The hybrid also uses Qwen attribution decisions, masks retailer clauses, checks property conflicts and withholds unsupported claims. The model can still make semantic errors. Inspect disputed fields before external use.

The server binds to loopback and is a local demo for one operator. Jobs run serially. The kill control terminates the Omega worker, while a running supervisor tool can finish and persist its result. Incomplete live jobs are reloaded on server restart. The system does not test external storefront transactions or guarantee independent physical product properties.
