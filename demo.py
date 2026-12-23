"""
Démo interactive de l'assistant agricole RAG.
Usage :
    python demo.py                        # hybride (défaut, prompt v2.1)
    python demo.py --retriever bm25       # BM25 seul
    python demo.py --retriever llm        # LLM seul (sans RAG)
    python demo.py --prompt v2            # prompt v2

Tapez 'q' ou 'quit' pour quitter.
"""
import argparse
import json
import sys
import textwrap
from pathlib import Path

import yaml

from src.generation.rag import VERSIONS, construire_retriever, repondre


def afficher_reponse(out: dict, passages: list, k: int) -> None:
    print()
    print("─" * 60)
    print("RÉPONSE :")
    print(textwrap.fill(out["answer"], width=70))

    if out.get("passages_envoyes"):
        print()
        print("PASSAGES SOURCES :")
        ids = out["passages_envoyes"]
        # construire un index chunk_id -> passage
        idx = {p["chunk_id"]: p for p in passages}
        for i, cid in enumerate(ids, 1):
            p = idx.get(cid)
            if p:
                doc = cid.rsplit("_", 2)[0]   # ex. oli_fr_002
                page = p.get("page", "?")
                extrait = p.get("text", "")[:200].replace("\n", " ")
                print(f"  [{i}] ({doc}, p.{page}) {extrait}…")
            else:
                print(f"  [{i}] {cid}")

    print()
    print(f"Recherche : {out['t_recherche_s']} s  |  Génération : {out['t_generation_s']} s"
          f"  |  Tokens : {out.get('tokens_prompt','?')} → {out.get('tokens_reponse','?')}")
    if out.get("refus_normalise"):
        print("[refus normalisé]")
    if out.get("traduite"):
        print("[réponse retraduita automatiquement]")
    if out.get("citations_invalides"):
        print(f"[attention : citations invalides détectées : {out['citations_invalides']}]")
    print("─" * 60)


def main():
    ap = argparse.ArgumentParser(description="Démo interactive assistant agricole RAG")
    ap.add_argument("--config", default="configs/config.yaml")
    ap.add_argument("--retriever", default="hybrid", choices=["hybrid", "bm25", "dense", "llm"],
                    help="hybrid (défaut), bm25, dense ou llm (sans RAG)")
    ap.add_argument("--prompt", default="v2.1", help="version du prompt : v2 ou v2.1")
    ap.add_argument("--temperature", type=float, default=0.3)
    ap.add_argument("--top-k", type=int, default=5)
    ap.add_argument("--host", default="http://localhost:11434")
    a = ap.parse_args()

    cfg = yaml.safe_load(open(a.config, encoding="utf-8"))

    if a.prompt not in VERSIONS:
        sys.exit(f"Prompt inconnu : {a.prompt}. Disponibles : {list(VERSIONS)}")

    # Charger les passages
    passages_path = Path(cfg["paths"]["processed"]) / "passages.jsonl"
    if not passages_path.exists():
        sys.exit(f"Passages introuvables : {passages_path}\n"
                 "Lancez d'abord : python -m src.ingestion.run")
    passages = [json.loads(l) for l in open(passages_path, encoding="utf-8")]
    print(f"{len(passages)} passages chargés.")

    # Choisir le retriever
    if a.retriever == "llm":
        version = "v2.1_sans_contexte" if "v2.1" in a.prompt else "v2_sans_contexte"
        retriever, bm25, dense = None, None, None
    else:
        version = a.prompt
        retriever_type = a.retriever   # hybrid / bm25 / dense

        # On force le type en modifiant temporairement cfg si besoin
        cfg_tmp = dict(cfg)
        cfg_tmp["retrieval"] = dict(cfg["retrieval"])
        if retriever_type == "bm25":
            cfg_tmp["retrieval"]["alpha"] = 0.0
        elif retriever_type == "dense":
            cfg_tmp["retrieval"]["alpha"] = 1.0
        # hybrid : alpha par défaut (0.7)

        print("Chargement des index (peut prendre quelques secondes)…")
        retriever, bm25, dense = construire_retriever(cfg_tmp, passages)

    llm_kwargs = dict(
        model=cfg["generation"]["model"],
        num_ctx=cfg["generation"].get("num_ctx", 4096),
        num_predict=cfg["generation"].get("num_predict", 400),
        temperature=a.temperature,
        seed=1,
        host=a.host,
        timeout=cfg["generation"].get("timeout_s", 300),
    )

    mode_label = {
        "hybrid": f"hybride α=0.7",
        "bm25":   "BM25 seul",
        "dense":  "E5 seul",
        "llm":    "LLM seul (sans RAG)",
    }[a.retriever]

    print(f"\n{'='*60}")
    print(f"  Assistant agricole RAG  —  {mode_label}  —  prompt {version}")
    print(f"  Modèle : {cfg['generation']['model']}  |  T={a.temperature}")
    print(f"{'='*60}")
    print("Posez une question en français ou en arabe.")
    print("Tapez 'q' pour quitter.\n")

    while True:
        try:
            question = input("Question > ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nAu revoir.")
            break

        if not question:
            continue
        if question.lower() in ("q", "quit", "exit"):
            print("Au revoir.")
            break

        try:
            out = repondre(
                question=question,
                retriever=retriever,
                bm25=bm25,
                dense=dense,
                passages=passages,
                k=a.top_k,
                llm_kwargs=llm_kwargs,
                version=version,
            )
            afficher_reponse(out, passages, a.top_k)
        except Exception as e:
            print(f"[erreur] {e}")


if __name__ == "__main__":
    main()
