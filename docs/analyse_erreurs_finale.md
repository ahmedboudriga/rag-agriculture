# Analyse d'erreurs finale (test, graine 1)

Rédigée après notation complète (69 réponses, 3 configurations). Les exemples proviennent de
`data/eval/grading/feuille_notation.csv`. Chaque section distingue ce qui est **démontré**
(observable dans les données) de ce qui est **supposé** (interprétation plausible non vérifiable
sans expérience supplémentaire).

---

## 1. Passage non retrouvé (défaut de recherche)

**Démontré.** La configuration B (BM25) a un bon passage dans le contexte pour 64 % des questions
avec réponse (test, final_report), contre 75 % pour C (hybride). Dans les 25 % restants pour C,
le modèle n'a aucune chance de répondre correctement.

Exemples :
- R019 / R047 (ar, résistance aux fongicides) : le passage qui contient la stratégie
  جهازي + تلامسي (ble_ar_001, p. 35) n'est pas dans le top 5 récupéré. Les deux configurations
  B et C récupèrent des passages sur les listes de fongicides (p. 50, 55) mais pas la page sur
  la stratégie d'alternance. Le modèle refuse, ce qui est cohérent avec les passages présents ;
  c'est un défaut de recherche, pas de génération.
- MRR hybride test = 0,596 contre 0,708 sur le dev : l'écart reflète en partie la sélection
  du paramètre α sur le dev (biais optimiste).

**Supposé.** L'écart de vocabulaire entre la question (langage courant) et le passage technique
explique probablement une partie des échecs BM25, comme observé sur le dev (q003, q007, q017).
Non vérifié sur le test.

---

## 2. Passage ambigu ou non suffisant

**Démontré.** Plusieurs réponses notées exactitude = 1 ont le bon passage dans le contexte mais
produisent une réponse incomplète.

Exemples :
- R003 / R010 (fr, brome rigide) : le passage [1] contient rotation 3 ans, labour profond,
  glyphosate et herbicide blé. Le modèle restitue glyphosate + herbicide mais omet systématiquement
  rotation et labour. Le passage est long et structuré en liste ; le modèle extrait les deux
  derniers items et ignore les premiers.
- R004 / R048 (ar, conditions de pulvérisation) : les 3 conditions climatiques sont restituées
  correctement mais "آلة معدلة وحسب الكميات المصادق عليها في الهكتار" est omis à chaque fois,
  alors qu'il figure dans le même passage. L'omission est reproductible sur les 3 graines.
- R043 (ar, olive savonneuse) : مكافحة ذبابة ثمار الزيتون figure explicitement dans le passage [1]
  mais n'est pas restituée. Les 3 autres mesures sont présentes.

**Supposé.** Le modèle (4 Mds de paramètres) tend à s'arrêter après avoir fourni une réponse
suffisante à ses yeux, sans balayer la totalité du passage source. Non démontré : une relecture
systématique passage par passage serait nécessaire.

---

## 3. Hallucination (information absente des passages)

**Démontré.** Plusieurs réponses du système A (LLM seul, sans passages) contiennent des
informations fausses et non vérifiables.

Exemples :
- R040 (fr, piégeage massif) : le modèle parle de pièges à écureuils avec des appâts en noix.
  La question porte sur la mouche de l'olive. Hallucination complète.
- R058 (fr, marge brute blé dur) : chiffres inventés (800–1 200 TND/ha), régions inexistantes
  (Métoula, Sidi Bouzid, Le Kef). La référence cite Jendouba, Siliana, Kairouan.
- R007 / R013 (fr, charbon / œil de paon) : le LLM seul parle de "fumée appliquée sur les rangs"
  pour le charbon, et cite "Verticilliopsis" pour l'œil de paon — deux erreurs factuelles graves.
- R022 (fr, irrigation céréales) : recommande le goutte-à-goutte au lieu de l'aspersion.
- R020 (ar, conditions de pulvérisation) : dit رطوبة منخفضة (humidité faible) alors que la
  référence exige ≥ 60 % — conseil inverse.

**Démontré, RAG.** Les hallucinations dans B et C sont plus rares mais existent :
- R041 (fr, injection engrais) : la réponse décrit le réservoir fermé (concentration variable,
  élevée au début) alors que la référence exige un taux constant. Le passage [1] décrit le
  réservoir fermé correctement ; c'est le modèle qui en tire une conclusion inexacte.
- R046 (ar, jذور زيتون) : ajoute "أنسجة طرية ثم بنية صلبة" absent du passage [2].

**Supposé.** La fréquence des hallucinations diminue fortement avec le RAG (A : 0 % exact,
C : 46 % exact) mais ne disparaît pas ; le modèle comble parfois les lacunes du passage
plutôt que de refuser. Lien avec la taille du modèle (4 Mds) : non vérifié.

---

## 4. Erreur de langue

**Démontré sur le dev.** Le prompt v2 produisait des réponses en français à des questions arabes
(2 cas sur 6 testés). Le prompt v2.1 corrige ce défaut : 0 erreur de langue sur le dev (v2.1,
29 questions). Sur le test (graine 1), final_report annonce 1,0 réponse retraduita par le code
pour C et 1,3 pour B en moyenne sur 3 graines — le garde-fou de retraduction intervient donc
rarement mais reste actif.

**Non vérifié sur le test.** La feuille de notation ne contient pas de colonne langue_sortie ;
les cas de mauvaise langue ne sont pas comptés individuellement sur le test.

---

## 5. Faux refus (bon passage présent, réponse refusée)

**Démontré.** Final_report : taux de faux refus C = 0,10, B = 0,11 (moyenne 3 graines). Sur
graine 1 (scores de génération) : C = 4/28 refus sur questions avec réponse, B = 7/28.

Mécanisme observé sur le dev : les règles du prompt v2.1 "traitent explicitement" et "répondent
directement" poussent le modèle à refuser quand la réponse nécessite une synthèse de plusieurs
passages ou quand la question est formulée de façon indirecte. Quatre cas persistants sur le dev
(q032, q034, q038, q040) même après v3, v4, v5.

Cas particulier R019 / R047 (refus non normalisé) : le modèle dit que "les documents ne
répondent pas" avec sa propre formulation au lieu du refus normalisé. Ces refus ne sont pas
détectés par le compteur automatique (gen_checks). Comptés manuellement dans final_report
comme refus après relecture.

**Supposé.** Le sur-refus est en partie lié à la capacité limitée du modèle (4 Mds) à synthétiser
plusieurs passages partiels en une réponse cohérente. Un modèle plus grand ferait probablement
moins de faux refus sur les mêmes passages.

---

## 6. Retraduction automatique

**Démontré.** Le code détecte les réponses en arabe à des questions en français (et inversement)
et les retraduit. Final_report : moyenne 1,0 retraduction pour C et 1,3 pour B sur 3 graines,
0 pour A. Ces cas correspondent probablement à des questions arabes dont le contexte dense en
français a basculé la langue de réponse, ou inversement.

**Supposé.** Le phénomène est rare (< 2 cas sur 32 en moyenne) et ne disparaît pas totalement
avec v2.1, ce qui suggère que la détection de langue par le modèle reste fragile sur les
questions courtes ou les questions dont le sujet est formulé dans une terminologie mixte.

---

## 7. Citation invalide

**Démontré.** Final_report annonce 0 citation invalide pour C et 0,7 pour B en moyenne sur
3 graines. Sur le test graine 1 :
- R048 (ar) : la réponse cite [11] alors que le contexte ne contient que 5 passages numérotés
  [1]–[5]. Final_report annonce 0 citation invalide pour C — ce cas est dans C. Contradiction
  possible : soit final_report compte sur les 3 graines et ce cas n'apparaît qu'en graine 1,
  soit le compteur ne détecte pas [11] (détecte peut-être uniquement des identifiants de passage
  comme `oli_fr_002_p43_c1`). À clarifier si le code est relu.

Sur le dev (journal) : 3 citations hors contexte détectées sur toutes les versions (q039 BM25,
q009 hybride dedup, q054 v4), dont 2 finissant par `p14_c3` comme l'exemple du prompt. Le
passage à l'exemple dans le prompt a été retiré en v5, ce qui a éliminé ce pattern.

---

## Résumé

| Catégorie | Démontré | Supposé | Configurations touchées |
|---|---|---|---|
| Passage non retrouvé | oui | — | B > C |
| Passage insuffisant | oui | — | B, C |
| Hallucination | oui | fréquence ↓ avec RAG | A surtout, B, C rarement |
| Erreur de langue | dev seulement | test non mesuré | B, C |
| Faux refus | oui | lié taille modèle | B > C |
| Retraduction | oui (compteur) | cause mixité langue | B, C |
| Citation invalide | R048 graine 1 | compteur partiel | B |
