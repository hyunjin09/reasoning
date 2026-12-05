"""Publish audited preference labels and construct a full, frozen Qwen workload."""
import argparse
from collections import Counter
from pathlib import Path
import json

from annotate import read_batch_rows, row_state
from common import (
    ELIGIBLE, N, ROOT, MODEL_DIR, canonical, combination_key, deduplicate_pairs, digest, eligible_change, freeze_diagnostics,
    indexed, item_prompt, now, read_json, read_rows, shuffle, verdict_passes, write_json, write_rows,
)

TRAIN_PROMPT = "Describe the visual facts needed to solve the question. Leave the calculation and final answer to the solver."


def pair_export(source, pair):
    prompt = {"role":"user","content":[{"type":"image","image":source["student_image"]},
             {"type":"text","text":item_prompt(source)+"\n\n"+TRAIN_PROMPT}]}
    def answer(text):
        return [{"role":"assistant","content":[{"type":"text","text":text}]}]
    return {"id":pair["pair_id"],"prompt":[prompt],"chosen":answer(pair["chosen"]),"rejected":answer(pair["rejected"])}


def verified_pairs(source, before, after):
    pairs = []
    seen = set()
    for record in [before, *([after] if after else [])]:
        for pair in record["pairs"]:
            key = pair["pair_id"]
            value = canonical(pair["rejected"])
            if (pair["id"]!=source["id"] or pair["chosen"]!=source["visual_premise"] or key in seen or value in seen
                    or not eligible_change(pair["chosen"],pair["rejected"])
                    or not verdict_passes(pair["image_review"],pair["text_review"],pair["visual_key"])):
                raise ValueError(f"Training gate failed for {key}")
            pairs.append(pair)
            seen.update((key,value))
    if len(pairs)>3 or (after and len(after["pairs"])>1):
        raise ValueError(f"Exceeded question-level limits for {source['id']}")
    return pairs


def export(run, final):
    source = row_state(run)
    approved = {r["id"] for r in source if r["decision"]=="accepted"}
    before = read_batch_rows(run,"initial")
    after = read_batch_rows(run,"expand") if final else {}
    if len(source)!=N or len(approved)!=ELIGIBLE or before.keys()!=approved or not after.keys()<=approved:
        raise ValueError("Source, main coverage or expansion is incomplete")
    if final:
        expected = {r["id"] for r in read_rows(run/"diagnostics/expansion_inputs.jsonl")}
        if after.keys()!=expected or len(after)>500:
            raise ValueError("Missing or over-budget revision")
    label_pairs, coverage, training = [], [], []
    seen_images = set()
    stage = "delivery" if final else "initial_delivery"
    target = run/stage
    target.mkdir(exist_ok=True)
    pool, extra_pool = [], []
    for row in source:
        key=row["id"]
        if key not in approved:
            continue
        extra_ids={p["pair_id"] for p in after.get(key,{}).get("pairs",[])}
        for pair in verified_pairs(row,before[key],after.get(key)):
            (extra_pool if pair["pair_id"] in extra_ids else pool).append((row,pair))
    selected = {}
    for row, pair in deduplicate_pairs(pool+extra_pool):
        selected.setdefault(row["id"],[]).append(pair)
    group_counts=Counter(combination_key(r) for r,p in pool+extra_pool)
    for row in source:
        key=row["id"]
        if key in approved:
            main_row = before[key]
            expansion = after.get(key)
            pairs = selected.get(key,[])
            decision = "paired" if pairs else "duplicate_combination" if group_counts[combination_key(row)] else "no_valid_pair"
            for pair in pairs:
                pair = pair | {"image_sha256":row["image_sha256"],"dataset":row["dataset"],
                               "qwen_diagnostic_feedback":bool(expansion and pair in expansion["pairs"])}
                training.append(pair_export(row,pair))
                label_pairs.append(pair)
            reason = (""
                      if pairs else "Another source ID with identical image, question and choices already supplies the allowed pairs"
                      if decision=="duplicate_combination" else (expansion or main_row)["reason"])
        else:
            pairs = []
            decision = "prior_excluded"
            reason = row["decision"]
        coverage.append({"id":key,"dataset":row["dataset"],"split":row["split"],"image_sha256":row["image_sha256"],
                         "status":decision,"pair_count":len(pairs),"pair_ids":[p["pair_id"] for p in pairs],"reason":reason})
        path=row["student_image"]
        if pairs and path not in seen_images:
            if digest(ROOT/path)!=row["student_image_sha256"]:
                raise ValueError(f"Wrong training image: {path}")
            seen_images.add(path)
    if len(indexed(training)) != len(label_pairs):
        raise ValueError("Duplicate training example")
    write_rows(target/"coverage.jsonl",coverage)
    write_rows(target/"verified_pairs.jsonl",label_pairs)
    write_rows(target/"train.en.jsonl",training)
    counts = {d:Counter(r["status"] for r in coverage if r["dataset"]==d) for d in ("geometry3k","mathbook")}
    summary={
        "at":now(),"stage":stage,"items":len(coverage),"eligible":len(approved),"pairs":len(training),
        "items_with_pairs":sum(r["status"]=="paired" for r in coverage), "coverage_by_dataset":counts,
        "pairs_by_dataset":Counter(r["dataset"] for r in label_pairs),
        "pairs_by_relation":Counter(r["relation_type"] for r in label_pairs),
        "image_files_verified":len(seen_images),"extra_pairs":sum(p["qwen_diagnostic_feedback"] for p in label_pairs),
        "audited_pairs_deduplicated":len(pool)+len(extra_pool)-len(label_pairs),
        "image_paths":"repository-root relative",
        "evaluation_use":"All Qwen diagnostics use these development sources; neither dataset is an untouched holdout for this method.",
    }
    write_json(target/"summary.json",summary)
    print(json.dumps(summary,ensure_ascii=False),flush=True)


def check_training(run, final):
    from transformers import AutoProcessor
    target = run/("delivery" if final else "initial_delivery")
    source = indexed(row_state(run))
    summary = read_json(target/"summary.json")
    coverage = indexed(read_rows(target/"coverage.jsonl"))
    pairs = indexed(read_rows(target/"verified_pairs.jsonl"),"pair_id")
    rows = indexed(read_rows(target/"train.en.jsonl"))
    assert coverage.keys()==source.keys() and len(coverage)==N
    assert pairs.keys()==rows.keys() and len(rows)==summary["pairs"]
    assert sum(r["pair_count"] for r in coverage.values())==len(rows)
    assert {p for c in coverage.values() for p in c["pair_ids"]}==pairs.keys()
    group_counts=Counter(combination_key(source[pair["id"]]) for pair in pairs.values())
    assert max(group_counts.values(),default=0)<=3
    processor=AutoProcessor.from_pretrained(MODEL_DIR,local_files_only=True)
    took=set()
    for key,r in rows.items():
        pair=pairs[key]
        item=source[pair["id"]]
        assert item["decision"]=="accepted" and r==pair_export(item,pair)
        visual=bool(r["prompt"][0]["content"][0]["image"])
        assert visual and r["chosen"]!=r["rejected"]
        for name in ("chosen","rejected"):
            messages=r["prompt"]+r[name]
            rendered=processor.apply_chat_template(messages,tokenize=False)
            assert rendered.count("<|image_pad|>")==1
            assert rendered.endswith(r[name][0]["content"][0]["text"]+"<|im_end|>\n")
            category=(item["dataset"],name)
            if category not in took:
                tensors=processor.apply_chat_template(messages,tokenize=True,return_dict=True,return_tensors="pt")
                assert tensors["image_grid_thw"].shape==(1,3)
                assert tensors["pixel_values"].shape[0]>0
                took.add(category)
    assert took=={(d,t) for d in ("geometry3k","mathbook") for t in ("chosen","rejected")}
    write_json(target/"verification.json",{"at":now(),"items":N,"pairs_checked":len(rows),
                                           "qwen_multimodal_loads":len(took),"sha256":digest(target/"train.en.jsonl")})


def diagnostic_manifest(run):
    target=run/"diagnostics"
    target.mkdir(exist_ok=True)
    if not (run/"initial_delivery/verification.json").exists():
        raise ValueError("Validate the initial labels before distributing them to Qwen")
    items=shuffle(row_state(run))
    pairs=read_rows(run/"initial_delivery/verified_pairs.jsonl")
    diagnostics=freeze_diagnostics(items,pairs)
    assert len(diagnostics)==ELIGIBLE
    counts=Counter(a["arm"] for r in diagnostics for a in r["requests"])
    assert counts["free"]==ELIGIBLE and counts["with_image"]==counts["text_only"]==len(pairs)
    smoke=[]
    for d in ("geometry3k","mathbook"):
        pool=[r for r in diagnostics if r["dataset"]==d]
        # At least four actual preference pairs per dataset. Include unpaired rows when available.
        sample=[r for r in pool if len(r["requests"])>1][:6]
        remainder=[r for r in pool if len(r["requests"])==1]+[r for r in pool if r not in sample and len(r["requests"])>1]
        selected=sample+remainder[:8-len(sample)]
        assert len(selected)==8
        smoke.extend(r["id"] for r in selected)
    write_json(target/"requests.json",diagnostics)
    write_json(target/"smoke_ids.json",smoke)
    write_json(target/"manifest.json",{"at":now(),"counts":counts,"items":len(diagnostics),"initial_pairs":len(pairs),
                                      "diagnostic_seed":621203,"has_unique_original_id":True,
                                      "comparison":"Same fixed candidate order; one A/B token, empty thinking block, with vs without image",
                                      "free":"Native thinking sampler, 40960 tokens, default Qwen generation parameters and fixed seed 42",
                                      "checkpoint":str(MODEL_DIR),"checkpoint_config_sha256":digest(MODEL_DIR/"config.json"),
                                      "model_archives":[{"name":p.name,"bytes":p.stat().st_size} for p in sorted(MODEL_DIR.glob("*.safetensors"))],
                                      "gold":"Excluded from Qwen prompts",
                                      "hashes":{"requests":digest(target/"requests.json"),"smoke_ids":digest(target/"smoke_ids.json")}})
    print(json.dumps(dict(counts)),flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("run",type=Path)
    p.add_argument("action",choices=("initial","final","prepare_qwen"))
    a=p.parse_args()
    run=a.run.resolve()
    if a.action=="prepare_qwen":
        diagnostic_manifest(run)
    else:
        final=a.action=="final"
        export(run,final)
        check_training(run,final)
