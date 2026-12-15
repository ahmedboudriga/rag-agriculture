"""Pipeline RAG : recherche (hybride) -> prompt numéroté -> génération Ollama -> contrôles.

Version du prompt : PROMPT_VERSION (à reporter dans le journal si le prompt change).
"""
import json
import re
import time
import http.client
import urllib.error
import urllib.request

import numpy as np

from src.evaluation.find import plie
from src.retrieval.retrievers import BM25Index, DenseIndex, HybridPondere, classement

PROMPT_VERSION = "v2"
REFUS_FR = "Je ne peux pas répondre à cette question avec les documents disponibles."
REFUS_AR = "لا أستطيع الإجابة عن هذا السؤال اعتمادا على الوثائق المتوفرة."
RAPPEL_FR = "Vérifiez auprès d'un technicien agricole."
RAPPEL_AR = "تحقق من ذلك لدى تقني فلاحي."

SYSTEM = f"""Tu es un assistant pour des agriculteurs et des techniciens agricoles tunisiens. Tu ne traites que de deux cultures : l'olivier et le blé (céréales).
Tu réponds UNIQUEMENT à partir des passages numérotés fournis dans le message.

Marche à suivre :
1. Vérifie d'abord que la question porte sur l'olivier ou le blé ET qu'au moins un passage répond précisément à ce qui est demandé. Un passage qui parle d'un sujet voisin ne suffit pas.
2. Si ce n'est pas le cas (autre culture, élevage, autre sujet, ou réponse absente des passages), écris uniquement la phrase de refus, sans rien ajouter.
3. Sinon, réponds en 2 à 4 phrases courtes, dans la langue demandée à la fin du message.
4. Après chaque information, cite le passage qui la contient entre crochets, par exemple [1] ou [2][3]. Ne cite que les numéros fournis.
5. N'ajoute aucune information qui ne figure pas dans les passages, même si tu la connais par ailleurs.

Phrase de refus en français : « {REFUS_FR} »
Phrase de refus en arabe : « {REFUS_AR} »

Exemple. Question : « Comment traiter le mildiou de la vigne ? » -> réponse : « {REFUS_FR} »"""

SYSTEM_V21 = f"""Tu es un assistant pour des agriculteurs et des techniciens agricoles tunisiens. Tu ne traites que de deux cultures : l'olivier et le blé (céréales).
Tu réponds UNIQUEMENT à partir des passages numérotés fournis dans le message.
Tu réponds TOUJOURS dans la langue de la question : une question en arabe reçoit une réponse en arabe, une question en français une réponse en français.

Marche à suivre :
1. Vérifie d'abord que la question porte sur l'olivier ou le blé, et qu'au moins un passage contient des informations qui permettent d'y répondre, même en partie.
2. Si la question porte sur une autre culture, un élevage ou un autre sujet, ou si aucun passage ne contient d'information utile pour y répondre, écris uniquement la phrase de refus, sans rien ajouter.
3. Sinon, réponds en 2 à 4 phrases courtes. Si les passages ne répondent qu'en partie, donne ce qu'ils disent et indique clairement ce qui manque.
4. Après chaque information, cite le passage qui la contient entre crochets, par exemple [1] ou [2][3]. Ne cite que les numéros fournis.
5. N'ajoute aucune information qui ne figure pas dans les passages, même si tu la connais par ailleurs.

Phrase de refus en français : « {REFUS_FR} »
Phrase de refus en arabe : « {REFUS_AR} »

Exemple. Question : « Comment traiter le mildiou de la vigne ? » -> réponse : « {REFUS_FR} »"""

SYSTEM_LLM = f"""Tu es un assistant pour des agriculteurs et des techniciens agricoles tunisiens. Tu ne traites que de deux cultures : l'olivier et le blé (céréales).
Réponds à la question en 2 à 4 phrases courtes, dans la langue de la question (français ou arabe).
Si la question ne concerne ni l'olivier ni le blé, écris uniquement : « {REFUS_FR} » (en arabe : « {REFUS_AR} »).
Si tu n'es pas sûr de la réponse, dis-le plutôt que d'inventer."""

# Baseline corrigée : la phrase de refus ne parle pas de « documents » (le modèle n'en a pas)
REFUS_SEUL_FR = "Je ne peux pas répondre à cette question."
REFUS_SEUL_AR = "لا أستطيع الإجابة عن هذا السؤال."
SYSTEM_LLM2 = f"""Tu es un assistant pour des agriculteurs et des techniciens agricoles tunisiens. Tu ne traites que de deux cultures : l'olivier et le blé (céréales).
Réponds à la question en 2 à 4 phrases courtes, dans la langue de la question (français ou arabe), avec tes propres connaissances.
Si la question ne concerne ni l'olivier ni le blé, écris uniquement : « {REFUS_SEUL_FR} » (en arabe : « {REFUS_SEUL_AR} »).
Si tu n'es pas sûr de la réponse, dis-le plutôt que d'inventer."""

# v2 : prompt de référence (ne pas modifier : il sert de point de comparaison)
# v2.1 : consigne de partielle réponse, refus normalisé par le code, réponse retraduite si mauvaise langue
VERSIONS = {"v2": dict(system=SYSTEM, normalise=False, corrige_langue=False),
            "v2.1": dict(system=SYSTEM_V21, normalise=True, corrige_langue=True),
            # baseline de la proposition : le même modèle seul, sans recherche ni citations
            "llm_seul": dict(system=SYSTEM_LLM, normalise=True, corrige_langue=True, sans_recherche=True),
            # llm_seul_v2 : même baseline sans la mention de « documents » dans le refus ; refus non remplacés
            "llm_seul_v2": dict(system=SYSTEM_LLM2, normalise=False, corrige_langue=True, sans_recherche=True)}

CONSIGNE_LANGUE = {"fr": "Réponds en français.", "ar": "أجب باللغة العربية فقط."}
RE_SENSIBLE = re.compile(
    r"fongicide|insecticide|herbicide|pesticide|acaricide|phytosanitaire|traitement|\bdoses?\b|cuivre|"
    r"mancoz|glyphosate|deltam[eé]thrine|kg/ha|l/ha|g/l|ml/l|"
    r"\b(?:مبيد\w*|جرعة|جرعات|نحاس\w*|رش|الرش|يرش|ترش)\b")


def langue_de(texte):
    ar = len(re.findall(r"[\u0600-\u06FF]", texte))
    lat = len(re.findall(r"[A-Za-z\u00C0-\u00FF]", texte))
    return "ar" if ar > lat else "fr"


def ajoute_rappel(texte, langue, refus):
    """Rappel de prudence ajouté par le code (pas par le modèle) si la réponse parle de produits ou de doses."""
    rappel = RAPPEL_AR if langue == "ar" else RAPPEL_FR
    if refus or rappel in texte or not RE_SENSIBLE.search(plie(texte)):
        return texte, False
    return texte.rstrip() + " " + rappel, True


def construire_retriever(cfg, passages, encoder=None):
    """Hybride pondéré : alpha * E5 + (1 - alpha) * BM25 (variante « plain »)."""
    r = cfg["retrieval"]
    bm25 = BM25Index(passages, "plain")
    dense = DenseIndex(passages, r["dense_model"], cfg["paths"]["processed"], encoder=encoder)
    return HybridPondere(bm25, dense, r.get("alpha", 0.7)), bm25, dense


def construire_prompt(question, passages_choisis, system=SYSTEM):
    blocs = [f"[{i}] (source : {p['doc_id']}, page {p['page']})\n{p['text']}"
             for i, p in enumerate(passages_choisis, 1)]
    user = ("Passages :\n\n" + "\n\n".join(blocs) + f"\n\nQuestion : {question}\n\n"
            + CONSIGNE_LANGUE[langue_de(question)])
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]


def appelle_ollama(messages, modele, host="http://localhost:11434", temperature=0.0, seed=42,
                   num_ctx=8192, num_predict=350, timeout=900, tentatives=3, attente=20):
    corps = {"model": modele, "messages": messages, "stream": False, "keep_alive": "30m",
             "options": {"temperature": temperature, "seed": seed, "num_ctx": num_ctx, "num_predict": num_predict}}
    req = urllib.request.Request(host.rstrip("/") + "/api/chat", data=json.dumps(corps).encode("utf-8"),
                                 headers={"Content-Type": "application/json"})
    derniere = None
    for essai in range(1, tentatives + 1):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            derniere = f"HTTP {e.code} : {e.read().decode('utf-8', 'replace')[:300]}"
        except (urllib.error.URLError, http.client.HTTPException, ConnectionError, TimeoutError, OSError) as e:
            derniere = repr(e)
        print(f"   [Ollama indisponible, essai {essai}/{tentatives}] {derniere}")
        if essai < tentatives:
            time.sleep(attente)
    raise SystemExit(
        f"Ollama n'a pas répondu après {tentatives} essais ({derniere}).\n"
        "Vérifiez : « ollama ps », « free -h » (mémoire libre), « systemctl status ollama » ou le terminal "
        "où tourne « ollama serve ». Un manque de mémoire est la cause la plus fréquente : fermez d'autres "
        "programmes ou baissez generation.num_ctx (4096). Les réponses déjà obtenues sont enregistrées : "
        "relancez la même commande pour reprendre.")


def analyse_reponse(texte, k):
    """Contrôles automatiques (aide à l'évaluation humaine, pas un jugement)."""
    cites = [int(x) for grp in re.findall(r"\[([\d\s,;]+)\]", texte) for x in re.findall(r"\d+", grp)]
    f = plie(texte)
    refus = ("ne peux pas repondre" in f) or ("لا استطيع الاجابة" in f)
    return dict(citations=sorted(set(c for c in cites if 1 <= c <= k)),
                citations_invalides=sorted(set(c for c in cites if not 1 <= c <= k)),
                refus_detecte=refus, sans_citation=(not refus and not cites))


def traduit(texte, langue_cible, llm_kwargs):
    """Retraduit une réponse rédigée dans la mauvaise langue (v2.1 seulement)."""
    nom = "arabe" if langue_cible == "ar" else "français"
    msgs = [{"role": "system", "content": f"Tu traduis en {nom}. Conserve exactement les références entre crochets "
                                          "comme [1], les nombres, les unités et les noms scientifiques. "
                                          "Réponds uniquement par la traduction."},
            {"role": "user", "content": texte}]
    return appelle_ollama(msgs, **llm_kwargs)["message"]["content"].strip()


def repondre(question, retriever, bm25, dense, passages, k, llm_kwargs, version="v2"):
    cfg_v = VERSIONS[version]
    sans = cfg_v.get("sans_recherche", False)
    t0 = time.time()
    if sans:
        choisis = []
        msgs = [{"role": "system", "content": cfg_v["system"]},
                {"role": "user", "content": f"Question : {question}\n\n{CONSIGNE_LANGUE[langue_de(question)]}"}]
    else:
        sc = retriever.scores(question)
        top = classement(sc, k)
        choisis = [passages[i] for i in top]
        msgs = construire_prompt(question, choisis, cfg_v["system"])
    t1 = time.time()
    rep = appelle_ollama(msgs, **llm_kwargs)
    brut = rep["message"]["content"].strip()
    lq = langue_de(question)
    refus = analyse_reponse(brut, k)["refus_detecte"]
    base, refus_normalise, traduite = brut, False, False
    if refus and cfg_v["normalise"]:
        base = REFUS_AR if lq == "ar" else REFUS_FR      # phrase exacte, sans citations parasites ni autre langue
        refus_normalise = base != brut
    elif not refus and cfg_v["corrige_langue"] and langue_de(brut) != lq:
        base, traduite = traduit(brut, lq, llm_kwargs), True
    texte, rappel = ajoute_rappel(base, lq, refus)
    out = dict(answer=texte, answer_llm=brut, rappel_ajoute=rappel, langue_question=lq,
               langue_reponse=langue_de(base), mauvaise_langue=(not refus and langue_de(base) != lq),
               refus_normalise=refus_normalise, traduite=traduite,
               passages_envoyes=[p["chunk_id"] for p in choisis],
               dense_top1=None if sans else float(dense.scores(question).max()),
               bm25_top1=None if sans else float(bm25.scores(question).max()),
               t_recherche_s=round(t1 - t0, 2), t_generation_s=round(time.time() - t1, 1),
               tokens_prompt=rep.get("prompt_eval_count"), tokens_reponse=rep.get("eval_count"),
               prompt_tronque=bool(rep.get("prompt_eval_count", 0) >= llm_kwargs.get("num_ctx", 8192) - 5))
    out.update(analyse_reponse(base if not refus_normalise else brut, k))
    if sans:
        out["sans_citation"] = False      # pas de passages : l'absence de citation est normale
    return out