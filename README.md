# Assistant agricole RAG — olivier et blé

Projet semestriel NLP 2026-2027 · École Polytechnique de Sousse · Projet individuel · Ahmed Boudriga 5DS2

Un système de génération augmentée par la recherche (RAG) qui répond aux questions d'agriculteurs tunisiens en français et en arabe, à partir d'un corpus de documents techniques, avec citation des passages sources et refus explicite lorsque le contexte est insuffisant.

---

## Résultats principaux (jeu de test, graine 1, notation IA)

| Système | Réponse exacte | ≥ Partielle | Fidélité moy. | Faux refus / 28 | Hors périmètre refusé |
|---|---|---|---|---|---|
| A — LLM seul | 0 % [0–0] | 11 % [0–21] | — | 4 | 4 / 4 |
| B — RAG BM25 | 32 % [14–50] | 68 % [50–86] | 1,38 | 7 | 4 / 4 |
| C — RAG hybride α=0,7 | **46 % [29–64]** | **79 % [64–93]** | **1,54** | 4 | 4 / 4 |

Recherche (hybride, test) : MRR = 0,596 · Hit@5 = 0,750 · nDCG@10 = 0,621

---

## Description du système

- **Corpus** : 10 documents (397 pages, 899 passages, 200 mots / 40 de chevauchement). Olivier et blé. Français (89 %) et arabe (11 %). Sources : Tunisie, Maroc, Algérie, France.
- **Recherche** : BM25 « plain » + embeddings `intfloat/multilingual-e5-small`, fusion hybride pondérée α = 0,7, top 5 passages.
- **Génération** : `gemma3:4b` via Ollama (CPU), prompt v2.1, contexte 4096 tokens, 400 tokens max.
- **Évaluation** : 75 questions (43 dev + 32 test dont 28 avec réponse et 4 hors périmètre), 3 graines, température 0,3. Notation par IA (Claude), accord humain/IA 50 % exact, 90 % à un point près.

---

## Structure du dépôt

```
configs/        config.yaml, prompts/
data/
  sources.csv   registre des 10 documents (provenance, langue, licence)
  eval/         questions.csv (jeu de test + dev)
  raw/          PDFs source — non versionnés, à télécharger
  processed/    passages.jsonl, index — non versionnés, à générer
docs/           journal_methode.md, protocole, analyse d'erreurs, freeze
results/        métriques de recherche et de génération, scores de notation
scripts/        outils de vérification
src/
  ingestion/    extraction PDF + découpage en passages
  retrieval/    BM25Index, DenseIndex, HybridPondere
  generation/   pipeline RAG, prompt, garde-fous
  evaluation/   retrieval_eval, grading, final_report
app.py          interface Streamlit
demo.py         démo interactive en terminal
```

---

## Installation

Python 3.12, Ubuntu. Ollama doit être installé séparément.

```bash
git clone https://github.com/ahmedboudriga/rag-agriculture.git
cd rag-agriculture
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

Télécharger et lancer le modèle :

```bash
ollama pull gemma3:4b
ollama serve          # dans un terminal séparé, ou en tâche de fond
```

---

## Obtenir les données

Le corpus n'est pas redistribué. Téléchargez chaque document depuis son URL d'origine (voir `data/sources.csv`, colonne `url`) et placez-le dans `data/raw/` sous le nom indiqué dans la colonne `fichier_local`.

Documents nécessaires (statut `retenu` ou `candidat`) :

| fichier | source |
|---|---|
| `data/raw/oli_fr_001.pdf` | https://www.iliachamber.gr/wp-content/uploads/2023/02/guide_phyto_olivier_2016_F1227456354.pdf |
| `data/raw/oli_fr_002.pdf` | http://www.iosfax.agrinet.tn/annonce/Manuel%20d'irrigation%20agencee.pdf |
| `data/raw/oli_fr_003.pdf` | https://www.agrimaroc.net/bulletins/btta_183.pdf |
| `data/raw/oli_ar_001.pdf` | http://www.iosfax.agrinet.tn/annonce/Document%20Technique/Fiches%20%20finale%209%20-%20maladies%20de%20l'olivier%20%20(Mohamed%20Ali%20Triki)%20.pdf |
| `data/raw/ble_fr_002.pdf` | https://hdl.handle.net/20.500.11766/7529 |
| `data/raw/ble_fr_003.pdf` | https://www.cahiersagricultures.fr/articles/cagri/pdf/2020/01/cagri200045.pdf |
| `data/raw/ble_fr_004.pdf` | https://www.agrimaroc.net/bulletins/btta_77.pdf |
| `data/raw/ble_fr_005.pdf` | https://www.itgc.dz/wp-content/uploads/2020/03/irrigation-finale-FR_optimize_compressed.pdf |
| `data/raw/ble_ar_001.pdf` | https://www.nasraouibouzid.tn/Livres/Livre6Arabe.pdf |
| `data/raw/ble_ar_002.pdf` | https://www.onagri.nat.tn/uploads/docagri/302-AG.pdf |

`ble_fr_002` est un scan : l'OCR Tesseract (français) est appliqué automatiquement. Les autres documents sont en texte natif.

---

## Reproduire les résultats

Toutes les commandes sont à lancer depuis la racine du projet avec le venv activé.

### 1. Extraire et découper le corpus

```bash
python -m src.ingestion.extract
python -m src.ingestion.chunk --freeze
```

Produit `data/processed/pages.jsonl` et `data/processed/passages.jsonl` (899 passages).

### 2. Évaluation de la recherche (test)

```bash
python -m src.evaluation.retrieval_eval --split test --final --equiv --bm25-hybride plain
```

Produit `results/retrieval_test.json`.

### 3. Génération sur le test (3 modes, 3 graines)

```bash
python -m src.generation.generate --split test --allow-test \
    --temperature 0.3 --seeds 1,2,3 --tag final --equiv
```

Produit les fichiers `results/generation/test_*.jsonl`.

### 4. Résumé automatique et rapport final

```bash
python -m src.evaluation.gen_summary --split test --tag final
python -m src.evaluation.final_report
```

### 5. Scores de notation (graine 1)

```bash
python -m src.evaluation.grading score
```

Produit `results/grading_scores.csv`.

> **Note** : les résultats finaux utilisent le classement dédoublonné (`--equiv`). Les graines aléatoires sont fixées par `--seeds`. La reproductibilité exacte dépend de la version d'Ollama et de gemma3:4b ; les résultats doivent rester proches à ±1 question près.

---

## Lancer la démo

### Interface Streamlit (recommandé)

```bash
streamlit run app.py
```

Ouvre http://localhost:8501. Choisissez le mode (hybride / BM25 / LLM seul), entrez une question en français ou en arabe, et cliquez sur **Envoyer**.

### Terminal interactif

```bash
python3 demo.py                   # hybride, prompt v2.1
python3 demo.py --retriever bm25  # BM25 seul
python3 demo.py --retriever llm   # LLM seul
```

### Exemples de questions

| Français | Arabe |
|---|---|
| Quel Kc utiliser pour de jeunes oliviers ? | كم أحتاج من البوتاس لمردود 40 قنطار ؟ |
| Comment lutter contre le brome rigide ? | في أي ظروف جوية أرش المبيد الفطري على القمح ؟ |
| Quelle méthode d'irrigation pour les céréales ? | ما هي أنواع طرق الوقاية من الأمراض الفطرية ؟ |
| Comment traiter la tomate ? ← refusé | كيف أزرع الطماطم ؟ ← refusé |

---

## Limites déclarées

- 10 documents au lieu des ~100 annoncés dans la proposition ; jeu de test de 32 questions.
- Corpus dominé par un manuel d'irrigation (oli_fr_002, 193 passages dupliqués, décalage de 96 pages dans le PDF — corrigé par déduplication).
- Arabe sous-représenté (11 % des passages).
- Licences de 8 documents non vérifiées formellement (documents publics, usage académique non commercial).
- Jeu de test utilisé à plusieurs reprises avant l'évaluation finale (déclaré dans `docs/journal_methode.md`).
- Notation par IA (Claude) au lieu d'une évaluation humaine complète ; accord humain/IA 50 % exact, 90 % à un point près (20 réponses, graine 1).
- Questions et références arabes non relues par un locuteur natif spécialisé.

---

## Usage de l'IA générative

L'IA générative (Claude) a été utilisée pour : aide à la rédaction des questions du jeu de test (contrôle manuel des passages de référence par l'auteur), génération et débogage de code, rédaction de documentation, notation des 69 réponses de la feuille d'évaluation. Déclaré dans le rapport.

---

## Licence du code

Code source : MIT. Le corpus n'est pas redistribué.
