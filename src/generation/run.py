"""Génération sur les questions d'un split (dev par défaut).

Usage (racine du projet, ollama serve actif) :
    python -m src.generation.run --smoke                       # 3 questions de dev pour essayer
    python -m src.generation.run --split dev --seed 42         # tout le dev (reprend là où il s'est arrêté)
    python -m src.generation.run --split test --final --temperature 0.3 --seed 1   # fin de projet
Sortie : results/generation_<tag>.jsonl (une ligne par question). Relancer la même commande
reprend l'exécution : les questions déjà traitées ne sont pas refaites.
"""
import argparse
import csv
import datetime
import json
import os
import sys
from pathlib import Path

import yaml

from src.generation.rag import VERSIONS, construire_retriever, repondre


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs/config.yaml")
    ap.add_argument("--questions", default="data/eval/questions.csv")
    ap.add_argument("--split", default="dev", choices=["dev", "test"])
    ap.add_argument("--final", action="store_true")
    ap.add_argument("--smoke", action="store_true", help="3 questions de dev : une FR, une AR, une hors domaine")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--model", default="")
    ap.add_argument("--temperature", type=float, default=None)
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--top-k", type=int, default=None)
    ap.add_argument("--prompt", default="", help="version du prompt : v2 (référence) ou v2.1")
    ap.add_argument("--retriever", default="hybrid", choices=["hybrid", "bm25", "dense"])
    ap.add_argument("--tag", default="")
    ap.add_argument("--host", default=os.environ.get("OLLAMA_HOST", "http://localhost:11434"))
    a = ap.parse_args()

    cfg = yaml.safe_load(open(a.config, encoding="utf-8"))
    g = cfg["generation"]
    version = a.prompt or g.get("prompt_version", "v2")
    if version not in VERSIONS:
        sys.exit(f"Version de prompt inconnue : {version}. Choix : {list(VERSIONS)}")
    modele = a.model or g["model"]
    if not modele:
        sys.exit("Aucun modèle : renseignez generation.model dans la config ou utilisez --model.")
    temp = g.get("temperature", 0.0) if a.temperature is None else a.temperature
    seed = g.get("seed", 42) if a.seed is None else a.seed
    k = a.top_k or g.get("top_k_passages", 5)
    res = Path(cfg["paths"]["results"])
    res.mkdir(exist_ok=True)
    if a.split == "test":
        if not a.final:
            sys.exit("Le jeu de test se lit en fin de projet : relancez avec --final.")

    passages = [json.loads(l) for l in open(Path(cfg["paths"]["processed"]) / "passages.jsonl", encoding="utf-8")]
    qs = [r for r in csv.DictReader(open(a.questions, encoding="utf-8", newline="")) if r["split"] == a.split]
    if a.smoke:
        choix = []
        for lang, typ in (("fr", "answerable"), ("ar", "answerable"), ("fr", "hors_domaine")):
            r = next((r for r in qs if r["langue"] == lang and r["type"] == typ), None)
            if r:
                choix.append(r)
        qs = choix
    if a.limit:
        qs = qs[:a.limit]

    sans = VERSIONS[version].get("sans_recherche", False)
    suffixe = "" if sans or a.retriever == "hybrid" else f"_{a.retriever}"
    tag = a.tag or f"{modele}_{a.split}_t{temp}_s{seed}_{version}{suffixe}".replace(":", "-").replace("/", "-")
    sortie = res / f"generation_{tag}{'_smoke' if a.smoke else ''}.jsonl"
    faits = set()
    if sortie.exists():
        faits = {json.loads(l)["qid"] for l in open(sortie, encoding="utf-8")}
    restant = [r for r in qs if r["qid"] not in faits]
    print(f"{modele} | split {a.split} | T={temp} seed={seed} k={k} | prompt {version} | "
          f"{len(restant)} à faire sur {len(qs)} -> {sortie}")
    if not restant:
        return

    if sans:
        retr = bm25 = dense = None
    else:
        print("chargement de la recherche (BM25 + E5 + hybride)...")
        hybride, bm25, dense = construire_retriever(cfg, passages)
        retr = {"hybrid": hybride, "bm25": bm25, "dense": dense}[a.retriever]
    llm = dict(modele=modele, host=a.host, temperature=temp, seed=seed,
               num_ctx=g.get("num_ctx", 8192), num_predict=g.get("num_predict", 350))
    for i, r in enumerate(restant, 1):
        out = repondre(r["question"], retr, bm25, dense, passages, k, llm, version)
        ligne = dict(qid=r["qid"], langue=r["langue"], type=r["type"], question=r["question"], modele=modele,
                     temperature=temp, seed=seed, prompt_version=version, split=a.split,
                     retriever=None if sans else a.retriever,
                     date=datetime.datetime.now().isoformat(timespec="seconds"), **out)
        with open(sortie, "a", encoding="utf-8") as f:
            f.write(json.dumps(ligne, ensure_ascii=False) + "\n")
        drap = [x for x, v in (("REFUS", out["refus_detecte"]), ("SANS-CITATION", out["sans_citation"]),
                               ("CITATION-INVALIDE", bool(out["citations_invalides"])),
                               ("PROMPT-TRONQUÉ", out["prompt_tronque"]),
                               ("MAUVAISE-LANGUE", out["mauvaise_langue"]), ("RAPPEL-AJOUTÉ", out["rappel_ajoute"]),
                               ("RETRADUITE", out["traduite"]), ("REFUS-NORMALISÉ", out["refus_normalise"])) if v]
        print(f"[{i}/{len(restant)}] {r['qid']} ({r['langue']}, {r['type']}) {out['t_generation_s']}s "
              f"{out['tokens_prompt']}+{out['tokens_reponse']} tok {' '.join(drap)}\n   {out['answer'][:300]}")
    if a.split == "test":
        with open(res / "test_runs.log", "a", encoding="utf-8") as f:
            f.write(f"{datetime.datetime.now().isoformat(timespec='seconds')} génération test lue : {tag}\n")


if __name__ == "__main__":
    main()