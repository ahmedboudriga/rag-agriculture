"""Évaluation de la recherche : Hit@k, Recall@k, MRR, nDCG@k.

Usage (racine du projet) :
    python -m src.evaluation.retrieval_eval                  # dev, tous les modes
    python -m src.evaluation.retrieval_eval --no-dense       # BM25 seul (sans télécharger E5)
    python -m src.evaluation.retrieval_eval --split test --final   # une seule fois, en fin de projet

Métriques sur les questions « answerable » de la séparation choisie.
Les questions hors_domaine / hors_corpus ne comptent pas dans ces métriques : leurs scores
du premier passage sont enregistrés pour fixer le seuil de refus (étape 6).
Passages de référence multiples : Hit@k = au moins un trouvé ; Recall@k = part des références trouvées.
"""
import argparse
import csv
import datetime
import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np
import yaml

from src.retrieval.retrievers import (BM25Index, DenseIndex, HybridPondere, HybridRRF, classement)

KS = (1, 3, 5, 10)


def metriques(rang_ids, gold, ks=KS):
    """rang_ids : liste ordonnée d'identifiants (au moins 100) ; gold : ensemble d'identifiants."""
    out = {}
    for k in ks:
        top = set(rang_ids[:k])
        out[f"hit@{k}"] = float(bool(top & gold))
        out[f"recall@{k}"] = len(top & gold) / len(gold)
    premier = next((i + 1 for i, c in enumerate(rang_ids) if c in gold), None)
    out["mrr"] = 1.0 / premier if premier else 0.0
    dcg = sum(1 / math.log2(i + 2) for i, c in enumerate(rang_ids[:10]) if c in gold)
    idcg = sum(1 / math.log2(i + 2) for i in range(min(len(gold), 10)))
    out["ndcg@10"] = dcg / idcg
    out["_premier"] = premier
    return out


def sha(chemin):
    return hashlib.sha256(open(chemin, "rb").read()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs/config.yaml")
    ap.add_argument("--questions", default="data/eval/questions.csv")
    ap.add_argument("--split", default="dev", choices=["dev", "test"])
    ap.add_argument("--final", action="store_true", help="obligatoire pour le test")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--no-dense", action="store_true")
    ap.add_argument("--bm25-hybride", default="", choices=["", "plain", "fold"],
                    help="variante BM25 de l'hybride (défaut : la meilleure MRR sur ce split)")
    a = ap.parse_args()

    cfg = yaml.safe_load(open(a.config, encoding="utf-8"))
    res_dir = Path(cfg["paths"]["results"])
    res_dir.mkdir(exist_ok=True)
    journal = res_dir / "test_runs.log"
    if a.split == "test":
        if not a.final:
            sys.exit("Le jeu de test se lit une seule fois, en fin de projet : relancez avec --final.")
        if not a.bm25_hybride:
            sys.exit("Sur le test, la variante BM25 de l'hybride doit être fixée d'avance (choisie sur le dev) : "
                     "ajoutez --bm25-hybride plain. Choisir sur le test serait une fuite.")
        if journal.exists() and not a.force:
            sys.exit(f"Le test a déjà été utilisé ({journal}). Refus.")

    passages = [json.loads(l) for l in open(Path(cfg["paths"]["processed"]) / "passages.jsonl", encoding="utf-8")]
    ids = [p["chunk_id"] for p in passages]
    questions = [r for r in csv.DictReader(open(a.questions, encoding="utf-8", newline=""))]
    if any(not r["split"] for r in questions):
        sys.exit("Séparation non attribuée : lancez validate --assign-split d'abord.")
    questions = [r for r in questions if r["split"] == a.split]
    rep = [r for r in questions if r["type"] == "answerable"]
    print(f"split {a.split} : {len(questions)} questions dont {len(rep)} avec réponse "
          f"({sum(r['langue'] == 'ar' for r in rep)} en arabe)")

    methodes = {"bm25_plain": BM25Index(passages, "plain"), "bm25_fold": BM25Index(passages, "fold")}
    dense = None
    if not a.no_dense:
        print("chargement / calcul des embeddings (1re fois : téléchargement du modèle)...")
        dense = DenseIndex(passages, cfg["retrieval"]["dense_model"], cfg["paths"]["processed"])
        methodes["dense"] = dense

    def evalue(idx):
        tot = []
        for r in rep:
            gold = {g.strip() for g in r["gold_chunk_ids"].split(";") if g.strip()}
            rang = [ids[i] for i in classement(idx.scores(r["question"]), 100)]
            tot.append(metriques(rang, gold))
        return tot

    # variante BM25 pour l'hybride : choisie sur ce split (dev) sauf demande explicite
    mrr_bm = {m: np.mean([x["mrr"] for x in evalue(methodes[m])]) for m in ("bm25_plain", "bm25_fold")}
    choisi = a.bm25_hybride or max(mrr_bm, key=mrr_bm.get).replace("bm25_", "")
    print(f"BM25 : MRR plain {mrr_bm['bm25_plain']:.3f} | fold {mrr_bm['bm25_fold']:.3f} -> hybride avec « {choisi} »")
    if dense is not None:
        bm = methodes[f"bm25_{choisi}"]
        methodes["hybrid_rrf"] = HybridRRF(bm, dense, cfg["retrieval"]["rrf_k"])
        for al in (0.3, 0.5, 0.7):
            methodes[f"hybrid_w{al}"] = HybridPondere(bm, dense, al)

    resultats, lignes = {}, []
    for nom, idx in methodes.items():
        ev = evalue(idx)
        resultats[nom] = {k: float(np.mean([x[k] for x in ev])) for k in ev[0] if k != "_premier"}
        for lang in ("fr", "ar"):
            sel = [x for x, r in zip(ev, rep) if r["langue"] == lang]
            if sel:
                resultats[nom][f"mrr_{lang}"] = float(np.mean([x["mrr"] for x in sel]))
                resultats[nom][f"hit@5_{lang}"] = float(np.mean([x["hit@5"] for x in sel]))
        for r in questions:
            sc = idx.scores(r["question"])
            top = classement(sc, 100)
            prem = ""
            if r["type"] == "answerable":
                gold = {g.strip() for g in r["gold_chunk_ids"].split(";") if g.strip()}
                prem = next((i + 1 for i, j in enumerate(top) if ids[j] in gold), "")
            lignes.append(dict(qid=r["qid"], langue=r["langue"], type=r["type"], theme=r["theme"], methode=nom,
                               rang_premier_gold=prem, top1_score=f"{sc[top[0]]:.4f}",
                               top5=";".join(ids[j] for j in top[:5])))

    colonnes = ["hit@1", "hit@3", "hit@5", "hit@10", "recall@5", "recall@10", "mrr", "ndcg@10"]
    print(f"\n{'méthode':14}" + "".join(f"{c:>10}" for c in colonnes))
    for nom, v in resultats.items():
        print(f"{nom:14}" + "".join(f"{v[c]:10.3f}" for c in colonnes))
    print(f"\n{'méthode':14}{'MRR fr':>10}{'MRR ar':>10}{'Hit@5 fr':>10}{'Hit@5 ar':>10}")
    for nom, v in resultats.items():
        print(f"{nom:14}" + "".join(f"{v.get(c, float('nan')):10.3f}" for c in ("mrr_fr", "mrr_ar", "hit@5_fr", "hit@5_ar")))

    base = f"retrieval_{a.split}"
    json.dump(dict(split=a.split, n_questions=len(rep), bm25_hybride=choisi, questions_sha256=sha(a.questions),
                   date=datetime.datetime.now().isoformat(timespec="seconds"), resultats=resultats),
              open(res_dir / f"{base}.json", "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    with open(res_dir / f"{base}_par_question.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(lignes[0]))
        w.writeheader()
        w.writerows(lignes)
    print(f"\n-> {res_dir/(base + '.json')} et {base}_par_question.csv")
    if a.split == "test":
        with open(journal, "a", encoding="utf-8") as f:
            f.write(f"{datetime.datetime.now().isoformat(timespec='seconds')} test lu, questions {sha(a.questions)[:12]}\n")


if __name__ == "__main__":
    main()