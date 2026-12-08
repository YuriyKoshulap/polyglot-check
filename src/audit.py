from __future__ import annotations
import json, re, unicodedata
from dataclasses import dataclass
import pandas as pd

LANGUAGE_NAMES = {"en":"English","uk":"Ukrainian","fr":"French","pl":"Polish"}

@dataclass
class AuditResult:
    scored: pd.DataFrame
    overall_score: float
    task_success: float
    consistency_score: float
    language_scores: pd.DataFrame
    category_scores: pd.DataFrame
    gap_table: pd.DataFrame
    review_queue: pd.DataFrame

def _normalize(text):
    text = unicodedata.normalize("NFKC", str(text or "")).strip()
    return re.sub(r"\s+"," ",text).casefold()

def _word_count(text):
    return len(re.findall(r"\b[\w’'-]+\b", str(text), flags=re.UNICODE))

def _bullet_count(text):
    lines=[x.strip() for x in str(text).splitlines() if x.strip()]
    pat=re.compile(r"^(?:[-*•]|\d+[.)])\s+")
    return sum(bool(pat.match(x)) for x in lines)

def _check_row(row):
    response=str(row.get("response","") or "").strip()
    check=row["check_type"]; expected=str(row.get("expected","") or ""); constraint=str(row.get("constraint","") or "")
    if not response: return False,"Missing response"
    if check=="exact":
        ok=_normalize(response)==_normalize(expected)
        return ok, "Exact answer matched" if ok else f"Expected: {expected}"
    if check=="bullet_count":
        target=int(constraint); count=_bullet_count(response)
        return count==target, f"{count} bullets found; expected {target}"
    if check=="json_exact":
        try:
            obj=json.loads(response); expected_obj=json.loads(expected)
        except Exception:
            return False,"Response is not valid JSON"
        ok=isinstance(obj,dict) and obj==expected_obj
        return ok, "JSON matched exactly" if ok else f"Expected exactly: {expected}"
    if check=="max_words":
        limit=int(constraint); count=_word_count(response)
        return count<=limit, f"{count} words; maximum {limit}"
    if check=="contains_code":
        ok=constraint in response
        return ok, f'Identifier "{constraint}" preserved' if ok else f"Missing identifier: {constraint}"
    if check=="contains_phrase":
        ok=_normalize(constraint) in _normalize(response)
        return ok, f'Required phrase "{constraint}" present' if ok else f"Missing exact phrase: {constraint}"
    if check=="prefix":
        ok=response.startswith(constraint)
        return ok, f'Correct prefix "{constraint}"' if ok else f"Required prefix: {constraint}"
    return False, f"Unknown check type: {check}"

def audit_responses(prompts, responses, model):
    p=prompts.copy(); r=responses.copy()
    p["test_id"]=p["test_id"].astype(str); p["language"]=p["language"].astype(str).str.lower()
    r["test_id"]=r["test_id"].astype(str); r["language"]=r["language"].astype(str).str.lower()
    m=r[r["model"].astype(str)==str(model)].copy()
    merged=p.merge(m[["test_id","language","response"]], on=["test_id","language"], how="left")
    merged["response"]=merged["response"].fillna("")
    checks=merged.apply(_check_row,axis=1)
    merged["pass"]=[x[0] for x in checks]
    merged["check_detail"]=[x[1] for x in checks]
    merged["score"]=merged["pass"].astype(int)*100
    merged["language_name"]=merged["language"].map(LANGUAGE_NAMES).fillna(merged["language"])
    task=float(merged["score"].mean()) if len(merged) else 0.0
    group_gap=merged.groupby("test_id")["score"].agg(lambda x:x.max()-x.min())
    consistency=float(100-group_gap.mean()) if len(group_gap) else 0.0
    overall=.65*task+.35*consistency
    language=(merged.groupby(["language","language_name"],as_index=False)
              .agg(score=("score","mean"),passed=("pass","sum"),tests=("test_id","count")))
    language["score"]=language["score"].round(1)
    category=merged.groupby(["language_name","category"],as_index=False).agg(score=("score","mean"))
    category["score"]=category["score"].round(1)
    pivot=merged.pivot_table(index=["test_id","title","category"],columns="language",values="score",aggfunc="mean")
    for lang in LANGUAGE_NAMES:
        if lang not in pivot.columns: pivot[lang]=pd.NA
    pivot=pivot.reset_index(); cols=list(LANGUAGE_NAMES)
    pivot["best_score"]=pivot[cols].max(axis=1); pivot["worst_score"]=pivot[cols].min(axis=1)
    pivot["language_gap"]=pivot["best_score"]-pivot["worst_score"]
    pivot["languages_failed"]=pivot[cols].apply(
        lambda row:", ".join(LANGUAGE_NAMES[l] for l in cols if pd.notna(row[l]) and row[l]<100),axis=1)
    gap=pivot.sort_values(["language_gap","test_id"],ascending=[False,True])
    failures=merged[~merged["pass"]].copy()
    if failures.empty:
        review=pd.DataFrame(columns=["Priority","Test","Category","Language","Why review","Model response"])
    else:
        pass_by_test=merged.groupby("test_id")["pass"].any().to_dict()
        failures["Priority"]=failures["test_id"].map(
            lambda t:"P1 — cross-language gap" if pass_by_test.get(t,False) else "P2 — shared failure")
        failures["Test"]=failures["test_id"]+" — "+failures["title"]
        failures["Language"]=failures["language_name"]
        failures["Why review"]=failures["check_detail"]
        failures["Model response"]=failures["response"]
        review=failures[["Priority","Test","category","Language","Why review","Model response"]].rename(columns={"category":"Category"})
        rank=review["Priority"].map({"P1 — cross-language gap":1,"P2 — shared failure":2})
        review=review.assign(_rank=rank).sort_values(["_rank","Test","Language"]).drop(columns="_rank").reset_index(drop=True)
    return AuditResult(merged,round(overall,1),round(task,1),round(consistency,1),language,category,gap,review)
