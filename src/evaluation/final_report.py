"""Synthèse automatique de l'évaluation finale (test) : 3 configurations x 3 exécutions.

Usage : python -m src.evaluation.final_report [--temperature 0.3] [--seeds 1 2 3]
Lit results/generation_*_test_t<T>_s<graine>_<version>.jsonl et data/eval/questions.csv.
Écrit results/final_generation_summary.json. Bibliothèque standard uniquement.
"""
import argparse
import csv
import glob
import json
import statistics

CONFIGS = [("A LLM seul", "llm_seul_v2"), ("B RAG BM25", "v2.1_bm25"), ("C RAG hybride", "v2.1")]


def charge(res, temp, seed, suffixe):
    fs = glob.glob(f"{res}/generation_*_test_t{temp}_s{seed}_{suffixe}.jsonl")
    if len(fs) != 1:
        return None
    out = {}
    for l in open(fs[0], encoding="utf-8"):
        if l.strip():
            r = json.loads(l)
            out.setdefault(r["qid"], r)
    return out


def metriques(rows, Q):
    rep = [r for r in rows.values() if r["type"] == "answerable"]
    hors = [r for r in rows.values() if r["type"] != "answerable"]
    gold = lambda r: {g.strip() for g in Q[r["qid"]]["gold_chunk_ids"].split(";") if g.strip()}
    m = {"questions avec réponse": len(rep), "questions hors périmètre": len(hors)}
    pct = lambda a, b: a / b if b else float("nan")
    m["refus sur questions avec réponse"] = pct(sum(r["refus_detecte"] for r in rep), len(rep))
    m["refus sur questions hors périmètre"] = pct(sum(r["refus_detecte"] for r in hors), len(hors))
    if rep and rep[0]["passages_envoyes"]:
        ok = [r for r in rep if gold(r) & set(r["passages_envoyes"])]
        ko = [r for r in rep if not gold(r) & set(r["passages_envoyes"])]
        m["bon passage dans le contexte"] = pct(len(ok), len(rep))
        m["faux refus (bon passage présent)"] = pct(sum(r["refus_detecte"] for r in ok), len(ok))
        m["réponse sans le bon passage"] = pct(sum(not r["refus_detecte"] for r in ko), len(ko))
    rep_ok = [r for r in rows.values() if not r["refus_detecte"]]
    m["réponses données"] = len(rep_ok)
    m["mauvaise langue"] = sum(bool(r["mauvaise_langue"]) for r in rep_ok)
    m["retraduites par le code"] = sum(bool(r.get("traduite")) for r in rows.values())
    m["sans citation (RAG)"] = sum(bool(r["sans_citation"]) for r in rep_ok)
    m["citation invalide"] = sum(bool(r["citations_invalides"]) for r in rep_ok)
    m["temps de génération moyen (s)"] = statistics.mean(r["t_generation_s"] for r in rows.values())
    return m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", default="results")
    ap.add_argument("--questions", default="data/eval/questions.csv")
    ap.add_argument("--temperature", default="0.3")
    ap.add_argument("--seeds", nargs="+", default=["1", "2", "3"])
    a = ap.parse_args()
    Q = {r["qid"]: r for r in csv.DictReader(open(a.questions, encoding="utf-8", newline=""))}
    sortie, tableau = {}, {}
    for nom, suf in CONFIGS:
        runs = {s: charge(a.results, a.temperature, s, suf) for s in a.seeds}
        manque = [s for s, v in runs.items() if v is None]
        if manque:
            print(f"[{nom}] fichiers manquants pour les graines {manque}")
        runs = {s: v for s, v in runs.items() if v}
        if not runs:
            continue
        par_graine = {s: metriques(v, Q) for s, v in runs.items()}
        agg = {}
        for cle in next(iter(par_graine.values())):
            vals = [m[cle] for m in par_graine.values() if cle in m]
            agg[cle] = vals
        # variabilité entre exécutions
        qids = sorted(set.intersection(*[set(v) for v in runs.values()]))
        same_refus = sum(len({v[q]["refus_detecte"] for v in runs.values()}) == 1 for q in qids)
        same_texte = sum(len({v[q]["answer"] for v in runs.values()}) == 1 for q in qids)
        agg["décision de refus identique entre exécutions"] = [same_refus / len(qids)]
        agg["texte de réponse identique entre exécutions"] = [same_texte / len(qids)]
        tableau[nom] = agg
        sortie[nom] = {"par_graine": par_graine, "n_graines": len(runs)}
    lignes = list(dict.fromkeys(k for agg in tableau.values() for k in agg))
    print(f"\n{'mesure':48}" + "".join(f"{n:>26}" for n in tableau))
    for k in lignes:
        ligne = f"{k:48}"
        for agg in tableau.values():
            v = agg.get(k)
            if not v:
                ligne += f"{'-':>26}"
            elif len(v) == 1:
                ligne += f"{v[0]:>26.2f}" if isinstance(v[0], float) else f"{v[0]:>26}"
            else:
                moy = statistics.mean(v)
                ligne += f"{moy:>12.2f} [{min(v):.2f}-{max(v):.2f}]".rjust(26) if isinstance(v[0], float) \
                    else f"{moy:>12.1f} [{min(v)}-{max(v)}]".rjust(26)
        print(ligne)
    json.dump(sortie, open(f"{a.results}/final_generation_summary.json", "w", encoding="utf-8"),
              indent=2, ensure_ascii=False)
    print(f"\n-> {a.results}/final_generation_summary.json")


if __name__ == "__main__":
    main()