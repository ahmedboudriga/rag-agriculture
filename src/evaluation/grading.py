"""Notation humaine anonymisée de l'évaluation finale.

  python -m src.evaluation.grading make            # crée la feuille à remplir et la clé secrète
  python -m src.evaluation.grading score           # calcule les résultats une fois la feuille remplie

Feuille : data/eval/grading/feuille_notation.csv  (contient des extraits de passages : ne PAS la versionner)
Clé     : data/eval/grading/cle_secrete.csv       (id -> configuration ; ne l'ouvrez pas avant d'avoir fini)
Seules les réponses NON refusées à des questions AVEC réponse sont à noter. Les refus et les questions
hors périmètre sont évalués automatiquement.

Grille (une ligne = une réponse) :
  exactitude : 0 = fausse ou contredit la référence ; 1 = partielle ou incomplète ; 2 = correcte
  fidelite   : 0 = contredit ou invente par rapport aux passages cités ; 1 = contient une part non soutenue
               par les passages ; 2 = tout est soutenu par les passages. (laisser vide si aucun passage n'est affiché)
"""
import argparse
import csv
import glob
import json
import os
import random
import statistics

CONFIGS = {"A": ("A LLM seul", "llm_seul_v2"), "B": ("B RAG BM25", "v2.1_bm25"), "C": ("C RAG hybride", "v2.1")}
DOSSIER = "data/eval/grading"


def charge_run(res, temp, seed, suffixe):
    fs = glob.glob(f"{res}/generation_*_test_t{temp}_s{seed}_{suffixe}.jsonl")
    if len(fs) != 1:
        raise SystemExit(f"fichier introuvable pour {suffixe}, graine {seed} : {fs}")
    out = {}
    for l in open(fs[0], encoding="utf-8"):
        if l.strip():
            r = json.loads(l)
            out.setdefault(r["qid"], r)
    return out


def make(a):
    Q = {r["qid"]: r for r in csv.DictReader(open(a.questions, encoding="utf-8", newline=""))}
    P = {c["chunk_id"]: c for c in map(json.loads, open(a.passages, encoding="utf-8"))}
    lignes, cle = [], []
    for code, (nom, suf) in CONFIGS.items():
        for qid, r in charge_run(a.results, a.temperature, a.seed, suf).items():
            if r["type"] != "answerable" or r["refus_detecte"]:
                continue
            if r.get("passages_envoyes"):
                idx = r["citations"] or list(range(1, len(r["passages_envoyes"]) + 1))
                txt = "\n\n".join(f"[{i}] ({P[r['passages_envoyes'][i - 1]]['doc_id']}, p. "
                                  f"{P[r['passages_envoyes'][i - 1]]['page']}) "
                                  f"{P[r['passages_envoyes'][i - 1]]['text']}" for i in idx
                                  if 1 <= i <= len(r["passages_envoyes"]))
            else:
                txt = ""
            lignes.append(dict(langue=r["langue"], question=Q[qid]["question"], reference_answer=Q[qid]["reference_answer"],
                               answer=r["answer"], passages_cites=txt, exactitude="", fidelite="", commentaire=""))
            cle.append(dict(config=code, qid=qid))
    ordre = list(range(len(lignes)))
    random.Random(20261215).shuffle(ordre)
    os.makedirs(DOSSIER, exist_ok=True)
    with open(f"{DOSSIER}/feuille_notation.csv", "w", encoding="utf-8", newline="") as f, \
            open(f"{DOSSIER}/cle_secrete.csv", "w", encoding="utf-8", newline="") as g:
        wf = csv.DictWriter(f, fieldnames=["id"] + list(lignes[0]))
        wg = csv.DictWriter(g, fieldnames=["id", "config", "qid"])
        wf.writeheader(); wg.writeheader()
        for n, i in enumerate(ordre, 1):
            ident = f"R{n:03d}"
            wf.writerow(dict(id=ident, **lignes[i]))
            wg.writerow(dict(id=ident, **cle[i]))
    print(f"{len(lignes)} réponses à noter -> {DOSSIER}/feuille_notation.csv")


def ic_bootstrap(vecs, f, n=5000, seed=42):
    """vecs : {config: [0/1 par question]} alignés ; f(vecs) -> statistique ; retourne (valeur, bas, haut)."""
    rng = random.Random(seed)
    k = len(next(iter(vecs.values())))
    sim = []
    for _ in range(n):
        idx = [rng.randrange(k) for _ in range(k)]
        sim.append(f({c: [v[i] for i in idx] for c, v in vecs.items()}))
    sim.sort()
    return f(vecs), sim[int(0.025 * n)], sim[int(0.975 * n)]


def score(a):
    Q = {r["qid"]: r for r in csv.DictReader(open(a.questions, encoding="utf-8", newline=""))}
    cle = {r["id"]: r for r in csv.DictReader(open(f"{DOSSIER}/cle_secrete.csv", encoding="utf-8", newline=""))}
    notes = {r["id"]: r for r in csv.DictReader(open(f"{DOSSIER}/feuille_notation.csv", encoding="utf-8", newline=""))}
    err = []
    grade = {}
    for ident, r in notes.items():
        c = cle[ident]
        if r["exactitude"].strip() not in {"0", "1", "2"}:
            err.append(f"{ident}: exactitude manquante ou invalide « {r['exactitude']} »")
            continue
        fid = r["fidelite"].strip()
        if c["config"] != "A" and fid not in {"0", "1", "2"} and r["passages_cites"].strip():
            err.append(f"{ident}: fidélité manquante ou invalide « {fid} »")
        grade[(c["config"], c["qid"])] = (int(r["exactitude"]), int(fid) if fid in {"0", "1", "2"} else None)
    if err:
        print("\n".join(err[:40]))
        raise SystemExit(f"{len(err)} problème(s) : complétez la feuille avant de calculer.")
    rep_qids = sorted(q for q, r in Q.items() if r["split"] == "test" and r["type"] == "answerable")
    hors_qids = sorted(q for q, r in Q.items() if r["split"] == "test" and r["type"] != "answerable")
    runs = {c: charge_run(a.results, a.temperature, a.seed, suf) for c, (nom, suf) in CONFIGS.items()}
    servi = {c: [1 if grade.get((c, q), (0, None))[0] == 2 else 0 for q in rep_qids] for c in CONFIGS}
    utile = {c: [1 if grade.get((c, q), (0, None))[0] >= 1 else 0 for q in rep_qids] for c in CONFIGS}
    print(f"\nTest : {len(rep_qids)} questions avec réponse, {len(hors_qids)} hors périmètre. Exécution notée : graine {a.seed}.")
    print(f"\n{'configuration':16}{'exacte (2)':>22}{'au moins partielle':>24}{'fidélité moy.':>16}{'faux refus':>13}{'hors périm. refusé':>20}")
    lignes_csv = []
    for c, (nom, _) in CONFIGS.items():
        d = ic_bootstrap({c: servi[c]}, lambda v: statistics.mean(v[c]))
        e = ic_bootstrap({c: utile[c]}, lambda v: statistics.mean(v[c]))
        fids = [g[1] for (cc, q), g in grade.items() if cc == c and g[1] is not None]
        faux = sum(runs[c][q]["refus_detecte"] for q in rep_qids)
        hors = sum(runs[c][q]["refus_detecte"] for q in hors_qids)
        print(f"{nom:16}{d[0]:>10.0%} [{d[1]:.0%}-{d[2]:.0%}]{e[0]:>12.0%} [{e[1]:.0%}-{e[2]:.0%}]"
              f"{(statistics.mean(fids) if fids else float('nan')):>14.2f}{faux:>9}/{len(rep_qids)}{hors:>14}/{len(hors_qids)}")
    print("\nDifférences appariées (réponses exactes sur les questions avec réponse, refus comptés comme échecs) :")
    for x, y in (("C", "A"), ("C", "B"), ("B", "A")):
        d = ic_bootstrap({x: servi[x], y: servi[y]}, lambda v: statistics.mean(v[x]) - statistics.mean(v[y]))
        print(f"  {CONFIGS[x][0]} - {CONFIGS[y][0]} : {d[0]:+.0%}  (IC 95 % [{d[1]:+.0%} ; {d[2]:+.0%}])")
    for ident, r in notes.items():
        lignes_csv.append(dict(id=ident, config=cle[ident]["config"], qid=cle[ident]["qid"], langue=r["langue"],
                               exactitude=r["exactitude"], fidelite=r["fidelite"], commentaire=r["commentaire"]))
    with open(f"{a.results}/grading_scores.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(lignes_csv[0]))
        w.writeheader(); w.writerows(lignes_csv)
    print(f"\n-> {a.results}/grading_scores.csv (sans le texte des passages : versionnable)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("commande", choices=["make", "score"])
    ap.add_argument("--results", default="results")
    ap.add_argument("--questions", default="data/eval/questions.csv")
    ap.add_argument("--passages", default="data/processed/passages.jsonl")
    ap.add_argument("--temperature", default="0.3")
    ap.add_argument("--seed", default="1")
    a = ap.parse_args()
    make(a) if a.commande == "make" else score(a)


if __name__ == "__main__":
    main()