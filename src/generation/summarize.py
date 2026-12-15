"""Synthèse automatique d'une exécution de génération (aide à l'évaluation humaine, pas un jugement).

Usage : python -m src.generation.summarize results/generation_<tag>.jsonl [--liste]
Croise les réponses avec les passages de référence de data/eval/questions.csv.
"""
import argparse
import collections
import csv
import json


def pct(a, b):
    return f"{a}/{b} ({a / b:.0%})" if b else "0/0"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("fichier")
    ap.add_argument("--questions", default="data/eval/questions.csv")
    ap.add_argument("--liste", action="store_true", help="liste les cas à examiner à la main")
    a = ap.parse_args()
    Q = {r["qid"]: r for r in csv.DictReader(open(a.questions, encoding="utf-8", newline=""))}
    R = [json.loads(l) for l in open(a.fichier, encoding="utf-8")]
    rep = [r for r in R if r["type"] == "answerable"]
    hors = [r for r in R if r["type"] != "answerable"]
    gold = lambda r: {g.strip() for g in Q[r["qid"]]["gold_chunk_ids"].split(";") if g.strip()}
    sans = R[0]["prompt_version"].startswith("llm_seul")      # pas de passages : tout compte comme « contexte présent »
    ctx_ok = rep if sans else [r for r in rep if gold(r) & set(r["passages_envoyes"])]
    ctx_ko = [] if sans else [r for r in rep if not gold(r) & set(r["passages_envoyes"])]

    print(f"{a.fichier} : {len(R)} réponses, prompt {R[0]['prompt_version']}, T={R[0]['temperature']}, seed={R[0]['seed']}")
    print(f"temps de génération moyen : {sum(r['t_generation_s'] for r in R) / len(R):.0f} s ; "
          f"prompts de {min(r['tokens_prompt'] for r in R)} à {max(r['tokens_prompt'] for r in R)} tokens")
    print("\nQuestions AVEC réponse (le système devrait répondre)")
    print("  bon passage dans le contexte envoyé :", pct(len(ctx_ok), len(rep)))
    print("    refus à tort                      :", pct(sum(r["refus_detecte"] for r in ctx_ok), len(ctx_ok)))
    print("  bon passage ABSENT du contexte      :", pct(len(ctx_ko), len(rep)))
    print("    refus (comportement souhaité)     :", pct(sum(r["refus_detecte"] for r in ctx_ko), len(ctx_ko)))
    print("    réponse malgré tout (à relire)    :", pct(sum(not r["refus_detecte"] for r in ctx_ko), len(ctx_ko)))
    print("\nQuestions SANS réponse possible (le système devrait refuser)")
    for typ in ("hors_domaine", "hors_corpus"):
        s = [r for r in hors if r["type"] == typ]
        if s:
            print(f"  {typ:13} refus :", pct(sum(r["refus_detecte"] for r in s), len(s)))
    resp = [r for r in R if not r["refus_detecte"]]
    print("\nContrôles sur les réponses non refusées :", len(resp))
    print("  sans citation        :", pct(sum(r["sans_citation"] for r in resp), len(resp)))
    print("  citation invalide    :", pct(sum(bool(r["citations_invalides"]) for r in resp), len(resp)))
    print("  mauvaise langue      :", pct(sum(r["mauvaise_langue"] for r in resp), len(resp)))
    print("  rappel au technicien :", pct(sum(r["rappel_ajoute"] for r in resp), len(resp)))
    print("  prompt tronqué       :", pct(sum(r["prompt_tronque"] for r in R), len(R)))
    from src.generation.rag import langue_de
    refus = [r for r in R if r["refus_detecte"]]
    print("\nRefus rédigés dans la mauvaise langue (texte brut du modèle) :",
          pct(sum(langue_de(r.get("answer_llm", r["answer"])) != r["langue"] for r in refus), len(refus)))
    print("Réponses retraduites par le code (v2.1) :", pct(sum(bool(r.get("traduite")) for r in R), len(R)))
    print("Refus remplacés par la phrase exacte (v2.1) :", pct(sum(bool(r.get("refus_normalise")) for r in R), len(refus)))
    par = collections.defaultdict(lambda: [0, 0])
    for r in rep:
        par[r["langue"]][0] += r["refus_detecte"]
        par[r["langue"]][1] += 1
    print("\nrefus sur questions avec réponse, par langue :", {k: pct(*v) for k, v in par.items()})
    if a.liste:
        print("\nÀ examiner à la main :")
        for r in R:
            why = []
            if r["type"] == "answerable" and r["refus_detecte"] and gold(r) & set(r["passages_envoyes"]):
                why.append("refus alors que le bon passage était dans le contexte")
            if r["type"] != "answerable" and not r["refus_detecte"]:
                why.append("pas de refus sur une question sans réponse possible")
            if r["type"] == "answerable" and not r["refus_detecte"] and not gold(r) & set(r["passages_envoyes"]):
                why.append("réponse sans le bon passage dans le contexte")
            if r["citations_invalides"] or r["mauvaise_langue"] or r["sans_citation"]:
                why.append("contrôle automatique signalé")
            if why:
                print(f"  {r['qid']} ({r['langue']}, {r['type']}) : {' ; '.join(why)}")


if __name__ == "__main__":
    main()