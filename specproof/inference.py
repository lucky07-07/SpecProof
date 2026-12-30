"""Stable revision digests and historical prompt fixtures. No model server or generation client."""
import hashlib, json
MODEL="qwen3:4b-instruct-2507-q4_K_M"
def generation(row):
    fields = sorted(row["fields"])
    # Model receives only category, inputs and field names. Never pass answers.
    product = {k:row[k] for k in ("category", "input_title", "input_description")}
    prompt = ("Extract product attributes from the supplier's title and description. "
              "Use only information explicitly stated for the product being sold. "
              "Never guess missing values. For every unsupported field, return null. "
              "For supported fields, copy the exact value as a continuous substring "
              "from the title or description. Do not normalize or rephrase. "
              "Return a single JSON object with these exact keys.\nFields: "
              + json.dumps(fields) + "\nProduct: " + json.dumps(product))
    schema = {"type":"object","properties":{k:{"type":["string","null"]} for k in fields},
              "required":fields, "additionalProperties":False}
    return {"model":MODEL, "stream":False,"format":schema,"prompt":prompt,
            "options":{"temperature":0,"seed":42,"num_ctx":4096,"num_predict":640}}

def review_request(row, draft):
    candidates = {key:v for key,v in draft.items() if v}
    product = {k:row[k] for k in ("category","input_title","input_description")}
    prompt = ("Audit these proposed catalog fields against the supplied title and description. "
              "The draft can be wrong even if a proposed value occurs verbatim. For each field, "
              "decide what the source actually attributes to the item being sold. "
              "Use DIRECT only when text clearly links that value to that exact property of that item. "
              "Use OTHER_ENTITY for a detail belonging to another entity, OTHER_PROPERTY for the wrong "
              "attribute, and UNCLEAR if the value requires a guess or is unsupported. "
              "Do not use outside knowledge. Respond with one verdict per proposed field.\nSource: "
              +json.dumps(product)+"\nProposals: "+json.dumps(candidates))
    verdict = {"type":"string","enum":["DIRECT","OTHER_ENTITY","OTHER_PROPERTY","UNCLEAR"]}
    schema = {"type":"object","properties":{k:verdict for k in candidates},
              "required":list(candidates), "additionalProperties":False}
    return {"model":MODEL,"stream":False,"format":schema,"prompt":prompt,
            "options":{"temperature":0,"seed":42,"num_ctx":4096,"num_predict":640}}


def sha(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True).encode()).hexdigest()
