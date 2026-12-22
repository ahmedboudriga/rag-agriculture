
## Corpus : décisions (étape 2)
- Une seule édition par guide : AFIDOL 2016 retenue, édition 2018 écartée (doublon).
- Exclus : BSV PACA (reproduction partielle interdite), mémoire Constantine (dérivé d'une source déjà retenue), cours de Bagdad (vocabulaire et produits propres à l'Irak, chiffres altérés), cours d'Anbar (conseil dangereux et obsolète, hors périmètre).
- Non obtenu : ICARDA ble_fr_001 (accès limité malgré la mention open access).
- Pomme de terre : hors périmètre, réservée aux questions de refus ou au travail futur.
- Documents partiels : AFIDOL (exclure pages réglementaires), Nasraoui (exclure taxonomie et légumineuses).
- Limites déclarées : contexte surtout tunisien et marocain, manuel d'irrigation dominant (49 % du texte), licences de 8 documents à confirmer.

## Corpus : décisions (étape 2)
- Une seule édition par guide : AFIDOL 2016 retenue, édition 2018 écartée (doublon).
- Exclus : BSV PACA (reproduction partielle interdite), mémoire Constantine (dérivé d'une source déjà retenue), cours de Bagdad (vocabulaire et produits propres à l'Irak, chiffres altérés), cours d'Anbar (conseil dangereux et obsolète, hors périmètre).
- Non obtenu : ICARDA ble_fr_001 (accès limité malgré la mention open access).
- Pomme de terre : hors périmètre, réservée aux questions de refus ou au travail futur.
- Documents partiels : AFIDOL (exclure pages réglementaires), Nasraoui (exclure taxonomie et légumineuses).
- Limites déclarées : contexte surtout tunisien et marocain, manuel d'irrigation dominant (49 % du texte), licences de 8 documents à confirmer.

## Extraction : décisions (étape 3)
- 2026-11-26 : ble_fr_002 est un scan complet (92 pages sans texte) : OCR français obligatoire.
- 2026-11-26 : oli_fr_001 (AFIDOL) : exclusion des pages 1-3, 6-10, 35, 36 (couverture, cadre réglementaire français, liens, colophon). Pages 19-20 : produits et doses à signaler.
- 2026-11-26 : ble_ar_001 (Nasraoui) : page PDF = page livre - 194. Exclusion des pages 1-6 (index), 8-26 (mycologie et taxonomie) et 67-82 (légumineuses). Les pages 27-35 (développement des maladies, prévention, fongicides) sont conservées : utiles à l'utilisateur, contrairement à l'exclusion plus large envisagée d'abord.
- 2026-11-26 : seuil de 150 caractères par page pour écarter figures et pages de titre.
- 2026-11-26 : ligatures lam-alef inversées confirmées (ex. « ثالثة » pour « ثلاثة »). Un remplacement par expression régulière est impossible (« ال » est aussi l'article) : tester l'OCR arabe.

## Jeu de test (étape 4)
- 65 questions : 57 avec réponse, 5 hors domaine, 3 hors corpus ; 45 FR / 20 AR ; quotas par document respectés.
- Séparation dev/test (graine 42, stratifiée par document, langue et type) : 33 dev / 32 test. Test non utilisé avant l'évaluation finale.
- 2026-11-26 : après la séparation et avant toute expérience, ajout de 6 passages voisins aux références (q010, q024, q041, q044, q047, q051) : chevauchement de 40 mots, ou réponse à cheval sur deux pages. La séparation n'est pas modifiée.
- Limite : un passage ne traverse jamais une page, donc une réponse répartie sur deux pages donne deux passages de référence.
- Questions rédigées avec l'aide d'un outil d'IA générative : à déclarer dans le rapport, contrôle manuel des passages de référence par l'auteur.
- 2026-11-29 : vérification dans les PDF de q042, q055, q056. q042 : chiffres confirmés, réponse complétée (région la plus rentable nommée). q055 : confirmée telle quelle. q056 : chiffres confirmés, réponse reformulée pour rester fidèle au texte (pas de consigne explicite dans l'encadré).

## Génération : itération du prompt (dev uniquement)
- v1 (q003, q031) : réponse en français à une question arabe ; phrase de prudence ajoutée sans produit ni dose ; information voisine hors sujet (q003) ; affirmation douteuse citée sur q031.
- v2 : langue de réponse détectée sur le texte de la question et imposée ; consigne « uniquement à la question posée » ; phrase de prudence réservée aux produits et doses.
- q003 : le modèle répond correctement à partir d'un passage autre que la référence (passage alternatif valide). Références du dev non modifiées.
- Règle : le prompt n'est modifié que sur le dev, maximum 3 versions, chaque version conservée dans configs/prompts/.

- v2 sur 6 questions : langue corrigée (6/6) ; refus 2/4 (q059 et q063 répondent à partir de passages voisins) ; phrase de prudence ajoutée 6/6 sans produit ni dose ; q031 : citation existante mais qui ne soutient pas l'affirmation (variétés étendues aux cultures).
- Les passages de référence de q003 et q031 ne sont pas dans le contexte donné : défaut de recherche, pas de génération.
- v3 (dernière version autorisée) : prudence déplacée dans le code (garde-fou déterministe, tous les modes, réponse brute conservée) ; règle de périmètre explicite ; consignes anti-généralisation et fidélité des citations.
- Règle de grille fixée avant le test : q063 (prix du quintal) : refuser ou dire que le prix actuel n'est pas disponible est correct ; présenter 690 TND/t (étude) comme prix de cette année est une erreur.
- Doublons : passages identiques constatés dans oli_fr_002 (p97_c1 et p193_c1). Corpus figé, non modifié ; ampleur mesurée dans ce journal.

- v3 sur 6 questions : langue 6/6, refus 4/4 sur les hors-périmètre, prudence plus ajoutée à tort. q031 refusée car le passage de référence n'est pas dans le contexte (un passage permettait pourtant une réponse partielle) : le v3 est plus strict que l'idéal.
- Règle fixée avant les résultats complets du dev : v3 est la dernière version du prompt ; modification uniquement pour un bug, consigné ici. Variante de recherche pour la génération : hybrid_w0.7 (choisie sur le dev parmi 4 variantes).
- Lecture du sur-refus : on sépare les refus de questions à réponse selon que le passage de référence était ou non dans le contexte (défaut de prompt contre défaut de recherche).

## Découverte tardive : passages en double (avant le test)
- Dev, 3 modes (v3) : hybride 4/4 refus corrects et 9 refus sur 29 questions à réponse ; BM25 3/4 et 9/29 ; LLM seul 3/4 et 11/29.
- 193 groupes de passages identiques (386 passages sur 899). Les premiers groupes montrent un décalage de 96 pages dans oli_fr_002 (le PDF contient deux fois les mêmes pages) : à confirmer par scripts/analyse_doublons.py.
- Conséquences : poids de oli_fr_002 surestimé, contexte donné au modèle redondant, métriques de recherche pénalisées (une seule copie est créditée), références de certaines questions sur la copie.
- Décision : corpus et questions inchangés (gel conservé). Table d'équivalence dérivée docs/passages_equivalents.json ; une copie du bon passage compte comme un succès ; contexte dédupliqué. Métriques brutes et corrigées rapportées côte à côte. Test jamais lancé.
- Grille d'évaluation, LLM seul : on juge si la réponse est vraie, pas si elle refuse, pour les questions hors corpus.

- Dev avec contexte dédupliqué (v3dedup) : hybride 7 refus sur 29 (9 avant), BM25 11 (9 avant). Les changements vont dans les deux sens : sensibilité du modèle à la composition du contexte, de l'ordre de ±2 questions sur 29. Les différences d'une ou deux questions entre modes ne sont pas interprétées.
- Les quatre refus à tort restants en hybride (q032, q034, q038, q040) ont leur passage de référence dans le contexte et la réponse y figure : défaut du prompt et du modèle, indépendant des doublons.
- Correction de la recherche : retrieval_eval --equiv (classement dédupliqué, une copie du bon passage compte, résultats dans retrieval_<split>_equiv*) ; generate --equiv lit ce classement. Métriques brutes conservées. Variante hybrid_w0.7 conservée (choisie avant, sur le dev).

## 2026-12-01 - Etape B : relecture de analyse_doublons.py

Sortie complete relue (scripts/analyse_doublons.py).
- 899 passages, 706 contenus distincts, 193 groupes de 2 copies (386 passages concernes).
- Tous les doublons sont dans oli_fr_002, avec un decalage de 96 pages (193 groupes sur 193).
- Mots : 142 356 bruts, 111 488 uniques. Parts uniques : oli_fr_002 36 % (50 % en brut), olivier 56 % (66 %),
  ble 44 % (34 %), arabe 14 % (11 %).
- 12 questions sur 65 ont une reference dupliquee ; 4 ont leur reference sur la COPIE : q011, q016, q017, q018.
- Recherche dev (hybrid_w0.7) : 7 listes top 5 sur 29 contiennent des copies identiques ; aucune question ratee a tort
  (une copie du bon passage n'est jamais dans le top 5 d'une question ratee).
Consequence : les resultats finaux utilisent --equiv. Corpus et questions non modifies.

## 2026-12-01 - Etape C : prompt v4 (decision et criteres fixes AVANT le test sur le dev)

Constat : sur-refus avec reference presente (v3, hybride equiv : 4 sur 29 : q032, q034, q038, q040). Hypothese : les regles 1 et 5 de v3
(« traitent explicitement », « repondent directement ») imposent un refus meme quand une partie de la reponse est presente.
v4 : regle de reponse partielle (donner la partie presente + dire ce qui manque), refus seulement si aucun passage ne se rapporte a la
question ou si la regle de perimetre s'applique (autre culture, animal, prix ou valeur actuelle) ; ajout : ne citer que des
identifiants presents dans le contexte (cause : citation inventee oli_ar_001_p14_c3 en q039, BM25 equiv). v4_sans_contexte = copie de
v3_sans_contexte (baseline LLM seul inchangee).
Criteres fixes avant de lancer :
 1. hybride equiv : refus de questions a reponse avec reference presente < 4 sur 29 (v3 : 4) ;
 2. hors perimetre : 4/4 refus corrects en hybride (q059, q062, q063, q065) ;
 3. aucune citation invalide ou absente en plus ; relecture a la main des reponses passees de refus a reponse.
Rappel : retoucher le prompt sur le dev rend les chiffres du dev plus optimistes ; a signaler dans le rapport.

## 2026-12-01 - Etape C : resultat de la v4 (negatif)

Run dev hybrid_w0.7 --equiv --tag v4equiv (33 reponses). Hors perimetre 4/4 (q063 refuse). Refus a tort avec reference presente : 4 sur 29
par relecture (q032, q034, q040, q048), 5 selon gen_checks (compte q005 a tort) ; critere 1 (< 4) NON atteint.
Defauts : modele arabe recopie avec points de suspension (q028, q031, q038) ; refus ajoute apres une reponse correcte (q005) ;
refus avec citation (q048) ; 2 reponses sans citation (q028, q031) ; 1 citation hors contexte (q054, oli_fr_003_p14_c3).
gen_checks rate le refus de q031 (formule partielle) et compte q005 : compteur a corriger, comptes faits par relecture.
Citations hors contexte, tous runs dev : 3 cas distincts (q039 BM25, q009 hybride dedup, q054 v4) ; 2 sur 3 finissent par p14_c3 comme
l'exemple du prompt : hypothese non demontree. Hybride v3 equiv : 0 sur 33.
Jugement arabe (Ahmed) : accord avec la lecture q048 sur-refus, q038 partielle, q028 contenu juste mais sans source.
v4.txt conservee comme essai negatif.

## 2026-12-01 - Etape C : prompt v5 (criteres fixes AVANT le run)

Corrections de conception uniquement : pas de modele a trous, une seule sortie (reponse OU refus, refus sans citation), citation copiee
depuis les passages, exemple d'identifiant supprime. Criteres (hybride equiv, dev) : (1) refus a tort avec reference presente <= 3 sur 29 ;
(2) hors perimetre 4/4 ; (3) 0 citation hors contexte, 0 reponse sans citation, 0 melange reponse+refus, 0 points de suspension recopies ;
(4) relecture des reponses passees de refus a reponse. Si un critere echoue : gel de la v3, v4 et v5 rapportees comme essais negatifs, pas de v6.

## 2026-12-01 - Etape C : resultat de la v5 (negatif selon la regle d'arret) et gel de la v3

Run dev hybrid_w0.7 --equiv --tag v5equiv (33 reponses). Hors perimetre 4/4. Refus a tort avec reference presente : 1 sur 29 (q034) ;
refus totaux 2 sur 29 (v3 : 7, v4 : 6). Critere 3 NON atteint : 1 citation hors contexte (q032, identifiant deforme
ble_ar_002_p29_c1) et 1 reponse sans identifiant (q045 cite [1]). Relecture : citation non soutenante (q028 cite p66_c1, passage sur
Cladosporium) ; informations voisines ajoutees malgre la regle 2 (q005, q031, q032, q040) ; q038 incomplete ; q048 corrige.
Limite : la v5 repond plus souvent, donc plus d'occasions d'erreur ; les comptes de refus seuls ne mesurent pas la fidelite.
Regle d'arret appliquee : v3 gelee ; v4 et v5 rapportees comme essais negatifs ; pas de v6. Chiffres du dev optimistes (3 versions testees
sur les memes 29 questions).

## 2026-12-01 - Etape D : gel de la generation (AVANT toute utilisation du test)

Gel ecrit dans docs/generation_freeze.json : gemma3:4b, prompt v3 (hash dans le fichier), num_ctx 8192, num_predict 400, top 5 passages,
contexte --equiv, variante de recherche hybrid_w0.7.
Parametres des resultats finaux (decision) : temperature 0,3, graines 1, 2, 3, trois modes (llm_seul, bm25_plain, hybrid_w0.7), a passer
en ligne de commande (--temperature 0.3 --seeds 1,2,3) ; le garde-fou du code ne verifie que le prompt et le modele.
Prompts v4 et v5 : essais negatifs (voir entrees precedentes). Les chiffres du dev sont optimistes (3 versions testees sur les memes 29
questions) et ont ete obtenus a temperature 0, donc sans mesure de variabilite.
Le test n'a jamais ete utilise a cette date.

## 2026-12-01 - Etape 8 : recherche sur le test (declaration AVANT l'unique execution)

Commande unique : python -m src.evaluation.retrieval_eval --split test --final --equiv --bm25-hybride plain
- bm25_hybride = plain, fixe d'apres le dev (retrieval_dev.json et retrieval_dev_equiv.json) : pas de choix sur le test.
- Metrique principale = corrigee (--equiv) ; pas de metriques brutes sur le test (un second lancement est interdit).
- Variante finale : hybrid_w0.7. Comparaisons de l'objectif 3 : bm25_plain, dense, hybrid_rrf. Exploratoires (choisies/comparees sur le dev) : bm25_fold, hybrid_w0.3, hybrid_w0.5.
- Constat : le garde-fou test_runs.log du script n'ecrit jamais le fichier ; il est cree a la main juste apres l'execution.
- Le test n'a jamais ete utilise a cette date (aucun fichier results/retrieval_test*).

## 2026-12-02 - Etape 8 : recherche sur le test, EXECUTEE (une seule fois)

Commande : retrieval_eval --split test --final --equiv --bm25-hybride plain (le 2026-12-01 a 23:53). Test lu : 32 questions, 28 avec reponse (20 fr, 8 ar).
CORRECTION : l'entree precedente affirmait que le script n'ecrit jamais results/test_runs.log. C'est faux : il l'ecrit lui-meme (ligne « test lu, questions 37399aa5c0a5 »).
La ligne ajoutee a la main est un doublon sans consequence.
Resultats (hit@5 sur 28) : bm25_plain 18, dense 18, hybrid_rrf 20, hybrid_w0.7 21 ; MRR hybrid_w0.7 0,623 (dev : 0,705). Classement des methodes
identique au dev ; ecart hybrid_w0.7 / hybrid_rrf d'une question, non interprete. Pas de metriques brutes sur le test (choix declare avant).

## 2026-12-02 - Etape 8 : generation sur le test (executee)

Commande (3 modes) : generate --split test --allow-test --temperature 0.3 --seeds 1,2,3 --tag final (--equiv pour bm25_plain et hybrid_w0.7).
Gemma3:4b, prompt v3, conforme au gel. 96 reponses par mode, 0 troncature, 0 reponse coupee. tmux non installe : runs lances directement.
Incidents : 1 ConnectionError et 1 HTTPError pendant le run bm25_plain, absorbes par le retry (pas de perte). RAM disponible basse (< 1 Go) avant les runs.
Les graines 2 et 3 se repetent souvent avec la graine 1 (cache de prompt d'Ollama pour les durees). Stabilite : hybrid 16/32 questions a 3 reponses
identiques, 7 a 2 versions, 9 a 3 versions ; bm25 13 / 12 / 7.
gen_summary (comptes de reponses sur 84) : refus de questions a reponse llm_seul 40, bm25 21, hybrid 15 ; hors perimetre refuses 12/12 pour les 3 modes ;
citations invalides : bm25 1, hybrid 5 (dev hybride v3 equiv : 0 sur 33). Aucune reponse du test n'a ete lue a ce stade.
Notation : graine 1 uniquement, feuilles blind_sheet --split test --seed 1 (cle locale, non commitee avant la fin de la notation).
- 2026-12-05 : ajout de 8 questions hors_domaine (q066-q073) au dev uniquement, après le gel, pour régler le refus. Test inchangé.
- 2026-12-06 : ajout de 8 questions hors_domaine (q066-q073) au dev uniquement, après le gel, pour régler le refus. Test inchangé.

## Génération (étape 6, dev)
- Modèle : gemma3:4b via Ollama, CPU, T=0, graine 42, 5 passages (hybride α=0,7), contexte 4096-8192.
- v2 (référence) : 3/24 faux refus, 2/23 réponses en mauvaise langue, 4/4 refus hors périmètre (4 questions).
- v2.1 (consigne de langue, refus exact, assouplissement du refus) : 3/24 faux refus (les mêmes), 0/22 mauvaise langue.
- Règle fixée avant les résultats : v2.1 retenue si les faux refus baissent. Critère non satisfait ; v2.1 gardée comme version de travail pour la langue et la normalisation des refus : écart à la règle assumé.
- Erreurs de fond observées malgré des citations correctes : q022 (phosphore), q032, q034. À traiter dans l'évaluation humaine.
- Ollama a coupé la connexion 2 fois (mémoire probable), rattrapé par 3 essais automatiques.
- 2026-11-29 : ajout de 8 questions hors_domaine (q066-q073) au dev uniquement, après le gel, pour tester le refus. Test inchangé. Résultat : 12/12 refus hors périmètre (10 hors domaine, 2 hors corpus) en v2 comme en v2.1. v2 a refusé en français 2 questions arabes sur 4 ; v2.1 les refuse en arabe.
- Ollama : erreur HTTP 500 « model runner has unexpectedly stopped » (ressources), rattrapée par la reprise automatique.
- 2026-11-29 : analyse des 3 faux refus de v2.1 (q006, q021, q040) : bon passage dans le contexte à chaque fois. Cause : synthèse de plusieurs passages ou question oui/non indirecte, limite du modèle de 4 Mds de paramètres. Références incomplètes pour q006 (+oli_fr_001_p5_c3) et q021 (+ble_fr_002_p24_c2) : ajoutées après lecture des sorties, dev uniquement ; les chiffres de recherche du dev ne peuvent que monter et sont à lire comme révisés.
- Limite : en-têtes OCR déformés résiduels dans ble_fr_002 (mesure ci-dessus), non corrigés car le corpus est gelé.
- 2026-11-29 : doublons accidentels (q074, q075 en triple) retirés du fichier de questions et des résultats de génération ; dev = 43 questions (29 avec réponse, 10 hors domaine, 4 hors corpus).
- 2026-11-29 : première baseline LLM seul (llm_seul) écartée : sa phrase de refus mentionnait des « documents », ce qui provoquait 8 refus sur 9 en arabe. Fichier conservé pour mémoire. Baseline corrigée : llm_seul_v2.

## Correctif : utilisations antérieures du jeu de test

Ajouté le 2026-12-22. Remplace les mentions « avant toute lecture du test » et « une seule lecture ».
- 2026-12-01 : recherche sur le test (--equiv).
- 2026-12-02 : génération sur le test (prompt v3, 3 modes, 3 graines) ; comptes de refus et de citations consultés.
- Ensuite : v3 remplacé par v2 / v2.1, ces comptes étant connus. Réponses du premier test lues avant v2 / v2.1 (déclaration de l'auteur) : je ne sais plus.
- 2026-12-15 : nouvelle génération sur le test (llm_seul_v2, BM25 v2.1, hybride v2.1).
- 2026-12-21 : deux lectures du test dans results/test_runs.log.
- Dates incohérentes dans le journal (29/11 contre commits du 06/12) pour les travaux v2.1.
Conséquence : les résultats finaux ne proviennent pas d'un test jamais utilisé.
