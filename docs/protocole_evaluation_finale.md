# Protocole de l'évaluation finale (figé avant toute lecture du jeu de test)

Date du gel : 2026-12-15

## Système évalué
- Corpus : docs/corpus_freeze.json (10 documents, 899 passages, 200 mots / 40 de chevauchement).
- Recherche : hybride pondéré, alpha = 0,7, BM25 « plain » (accents et diacritiques conservés), E5-small, 5 passages.
- Génération : gemma3:4b via Ollama (CPU), prompt v2.1, contexte 4096, réponse max 400 jetons.
- Choix faits sur le dev uniquement : variante BM25, alpha (0,7 retenu sur Hit@5, écart avec 0,5 non significatif), prompt v2.1 (écart à la règle fixée : critère « faux refus » non satisfait, gardé pour la langue et la normalisation des refus).

## Configurations comparées sur le test (32 questions)
A. LLM seul (llm_seul_v2). B. RAG avec BM25 seul. C. RAG hybride.
Trois exécutions par configuration : température 0,3, graines 1, 2, 3.

## Mesures
- Recherche (une seule lecture du test) : Hit@k, Recall@k, MRR, nDCG@10 ; BM25, E5 seul, hybrides (pondéré 0,3 / 0,5 / 0,7, RRF).
- Génération, automatique : taux de refus par type de question, langue, citations, variabilité entre exécutions.
- Génération, humaine : une exécution (graine 1) par configuration, réponses mélangées sans indication de la configuration, grille : exactitude (0/1/2), fidélité aux passages (0/1/2, sans objet pour A), refus correct (oui/non).

## Ce qui est interdit après ce gel
Modifier les prompts, la recherche, le corpus, ou les questions du test. Toute correction d'une référence du test est notée au journal avec sa date et son motif.

## Limites déjà connues
Voir docs/journal_methode.md (corpus de 10 documents, arabe 11 %, en-têtes OCR résiduels dans 46 % des passages de ble_fr_002, 8 licences non vérifiées, modèle de 4 milliards de paramètres sur CPU, jeu de test de 32 questions donc intervalles larges).

## Correctif : utilisations antérieures du jeu de test

Ajouté le 2026-12-22. Remplace les mentions « avant toute lecture du test » et « une seule lecture ».
- 2026-12-01 : recherche sur le test (--equiv).
- 2026-12-02 : génération sur le test (prompt v3, 3 modes, 3 graines) ; comptes de refus et de citations consultés.
- Ensuite : v3 remplacé par v2 / v2.1, ces comptes étant connus. Réponses du premier test lues avant v2 / v2.1 (déclaration de l'auteur) : je ne sais plus.
- 2026-12-15 : nouvelle génération sur le test (llm_seul_v2, BM25 v2.1, hybride v2.1).
- 2026-12-21 : deux lectures du test dans results/test_runs.log.
- Dates incohérentes dans le journal (29/11 contre commits du 06/12) pour les travaux v2.1.
Conséquence : les résultats finaux ne proviennent pas d'un test jamais utilisé.
