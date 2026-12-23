"""
Interface Streamlit — Assistant agricole RAG (olivier et blé)
Lancer : streamlit run app.py
"""
import json
import sys
from pathlib import Path

import streamlit as st
import yaml

# ── Configuration de la page ──────────────────────────────────────────────────
st.set_page_config(
    page_title="Assistant agricole RAG",
    page_icon="🌿",
    layout="centered",
)

# ── Chargement des ressources (mis en cache) ──────────────────────────────────
@st.cache_resource(show_spinner="Chargement des index…")
def charger_systeme(config_path: str = "configs/config.yaml"):
    cfg = yaml.safe_load(open(config_path, encoding="utf-8"))
    passages_path = Path(cfg["paths"]["processed"]) / "passages.jsonl"
    if not passages_path.exists():
        return None, None, None, None, cfg
    passages = [json.loads(l) for l in open(passages_path, encoding="utf-8")]
    from src.generation.rag import construire_retriever
    retriever, bm25, dense = construire_retriever(cfg, passages)
    return retriever, bm25, dense, passages, cfg


retriever, bm25, dense, passages, cfg = charger_systeme()

# ── Titre ─────────────────────────────────────────────────────────────────────
st.title("🌿 Assistant agricole RAG")
st.caption("Olivier · Blé · Français · عربي — gemma3:4b via Ollama")

if passages is None:
    st.error(
        "Les passages sont introuvables (`data/processed/passages.jsonl`). "
        "Lancez d'abord `python -m src.ingestion.run`."
    )
    st.stop()

st.success(f"{len(passages)} passages indexés — système prêt.")

# ── Barre latérale : réglages ─────────────────────────────────────────────────
with st.sidebar:
    st.header("⚙️ Réglages")

    mode = st.selectbox(
        "Mode de recherche",
        ["Hybride α=0,7 (recommandé)", "BM25 seul", "E5 seul", "LLM seul (sans RAG)"],
        index=0,
    )

    prompt_ver = st.selectbox("Version du prompt", ["v2.1", "v2"], index=0)

    temperature = st.slider("Température", 0.0, 1.0, 0.3, 0.05)
    top_k = st.slider("Passages récupérés (k)", 1, 10, 5)

    st.markdown("---")
    st.markdown("**Questions exemples**")
    exemples = [
        "Quel Kc pour de jeunes oliviers sans mesures locales ?",
        "Comment lutter contre le brome rigide ?",
        "كم أحتاج من البوتاس لمردود 40 قنطار ؟",
        "في أي ظروف جوية أرش المبيد الفطري على القمح ؟",
        "Comment traiter la tomate ?",   # doit être refusé
    ]
    for ex in exemples:
        if st.button(ex, use_container_width=True):
            st.session_state["question_input"] = ex

    st.markdown("---")
    st.caption("Projet NLP 2026-2027 · Ahmed Boudriga · 5DS2")

# ── Zone de saisie ────────────────────────────────────────────────────────────
question = st.text_area(
    "Posez votre question (français ou arabe) :",
    value=st.session_state.get("question_input", ""),
    height=90,
    key="question_input",
    placeholder="Ex : Comment décider si je dois traiter mon blé avec un fongicide ?",
)

col1, col2 = st.columns([1, 5])
with col1:
    envoyer = st.button("Envoyer 🚀", type="primary", use_container_width=True)
with col2:
    if st.button("Effacer", use_container_width=True):
        st.session_state["question_input"] = ""
        st.rerun()

# ── Traitement de la question ─────────────────────────────────────────────────
if envoyer and question.strip():
    from src.generation.rag import VERSIONS, repondre

    # Choisir le retriever selon le mode
    mode_map = {
        "Hybride α=0,7 (recommandé)": ("hybrid", prompt_ver),
        "BM25 seul":                  ("bm25",   prompt_ver),
        "E5 seul":                    ("dense",  prompt_ver),
        "LLM seul (sans RAG)":        ("llm",    "v2.1_sans_contexte" if "2.1" in prompt_ver else "v2_sans_contexte"),
    }
    ret_type, version = mode_map[mode]

    if version not in VERSIONS:
        st.error(f"Version de prompt inconnue : {version}")
        st.stop()

    # Adapter le retriever selon le type choisi
    if ret_type == "llm":
        ret_use, bm25_use, dense_use = None, None, None
    elif ret_type == "bm25":
        from src.generation.rag import construire_retriever as _cr
        cfg_b = dict(cfg); cfg_b["retrieval"] = dict(cfg["retrieval"]); cfg_b["retrieval"]["alpha"] = 0.0
        ret_use, bm25_use, dense_use = _cr(cfg_b, passages)
    elif ret_type == "dense":
        from src.generation.rag import construire_retriever as _cr
        cfg_d = dict(cfg); cfg_d["retrieval"] = dict(cfg["retrieval"]); cfg_d["retrieval"]["alpha"] = 1.0
        ret_use, bm25_use, dense_use = _cr(cfg_d, passages)
    else:
        ret_use, bm25_use, dense_use = retriever, bm25, dense

    llm_kwargs = dict(
        modele=cfg["generation"]["model"],
        num_ctx=cfg["generation"].get("num_ctx", 4096),
        num_predict=cfg["generation"].get("num_predict", 400),
        temperature=temperature,
        seed=1,
        host="http://localhost:11434",
        timeout=cfg["generation"].get("timeout_s", 300),
    )

    with st.spinner("Génération en cours…"):
        try:
            out = repondre(
                question=question.strip(),
                retriever=ret_use,
                bm25=bm25_use,
                dense=dense_use,
                passages=passages,
                k=top_k,
                llm_kwargs=llm_kwargs,
                version=version,
            )
        except Exception as e:
            st.error(f"Erreur lors de la génération : {e}")
            st.stop()

    # ── Affichage de la réponse ───────────────────────────────────────────────
    st.markdown("---")

    is_refus = out.get("refus_detecte", False)
    if is_refus:
        st.warning("⚠️ **Refus** — le système ne peut pas répondre avec les documents disponibles.")
        st.markdown(f"> {out['answer']}")
    else:
        st.markdown("### 💬 Réponse")
        st.markdown(out["answer"])

    # Métriques rapides
    c1, c2, c3 = st.columns(3)
    c1.metric("Recherche", f"{out['t_recherche_s']} s")
    c2.metric("Génération", f"{out['t_generation_s']} s")
    c3.metric("Tokens réponse", out.get("tokens_reponse", "—"))

    # Alertes
    if out.get("refus_normalise"):
        st.info("ℹ️ Refus normalisé automatiquement.")
    if out.get("traduite"):
        st.info("ℹ️ Réponse retraduita automatiquement dans la langue de la question.")
    if out.get("citations_invalides"):
        st.warning(f"⚠️ Citations invalides détectées : {out['citations_invalides']}")

    # Passages sources
    if out.get("passages_envoyes"):
        st.markdown("### 📄 Passages sources")
        idx = {p["chunk_id"]: p for p in passages}
        for i, cid in enumerate(out["passages_envoyes"], 1):
            p = idx.get(cid)
            if not p:
                continue
            doc = cid.rsplit("_", 2)[0]
            page = p.get("page", "?")
            texte = p.get("text", "").strip().replace("\n", " ")
            with st.expander(f"[{i}] {doc} — p. {page}"):
                st.write(texte)

    # Réponse brute du LLM (optionnel, dans un expander)
    with st.expander("🔍 Réponse brute du LLM"):
        st.code(out.get("answer_llm", ""), language=None)

elif envoyer and not question.strip():
    st.warning("Entrez une question avant d'envoyer.")
