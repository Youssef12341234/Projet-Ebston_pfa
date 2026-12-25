from datetime import datetime
from pathlib import Path
import html
import math

import joblib
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Diagnostic motopompes | PFA",
                   page_icon="⚙️", layout="wide",
                   initial_sidebar_state="expanded")

ROOT = Path(__file__).resolve().parents[1]
MODEL_PATH = ROOT / "models" / "modele_final.joblib"

st.markdown("""
<style>
:root {--navy:#12283f; --teal:#087f78; --muted:#52677a; --line:#dce5ed;}
[data-testid="stAppViewContainer"] {background:#f3f6fa;}
[data-testid="stSidebar"] {background:#e9eff5; border-right:1px solid #d8e2eb;}
.block-container {max-width:1320px; padding-top:2.2rem; padding-bottom:3rem;}
h1,h2,h3 {color:var(--navy); letter-spacing:-.025em;}
.hero {background:linear-gradient(115deg,#12283f 0%,#174458 65%,#087f78 100%);
 color:white; border-radius:20px; padding:30px 34px; margin-bottom:22px;
 box-shadow:0 8px 25px #18364d20; position:relative; overflow:hidden;}
.hero .eyebrow {font-size:11px; font-weight:700; letter-spacing:2.2px; color:#a4e3dc;}
.hero h1 {color:white; font-size:clamp(27px,3.1vw,43px); margin:8px 0 5px; line-height:1.15;}
.hero p {color:#d5e7ee; margin:0; font-size:15px;}
.brand {display:flex; align-items:center; gap:12px; color:var(--navy); margin:8px 0 20px;}
.brand strong {font-size:19px; display:block; line-height:1.25;}
.brand small {color:var(--muted); font-size:12px;}
.logo {width:43px; height:43px; border-radius:12px; background:var(--navy);
 display:grid; place-items:center; flex-shrink:0;}
.section-kicker {font-size:11px; letter-spacing:1.6px; font-weight:750; color:var(--teal);}
.panel-title {font-size:24px; font-weight:700; color:var(--navy); margin:3px 0 4px;}
.subtle {font-size:13px; color:var(--muted);}
[data-testid="stForm"] {background:white; border:1px solid var(--line);
 border-radius:18px; padding:22px 24px; box-shadow:0 3px 12px #12283f08;}
[data-testid="stFormSubmitButton"] button, .stButton button[kind="primary"] {
 background:var(--teal); color:white; border:0; border-radius:10px; font-weight:650;}
[data-testid="stFormSubmitButton"] button:hover {background:#066b65; color:white;}
.result {background:white; border:1px solid var(--line); border-radius:16px;
 padding:21px 23px; box-shadow:0 3px 12px #12283f08; margin:10px 0 16px;}
.result h2 {margin:7px 0 3px; font-size:29px;}
.pill {display:inline-block; padding:4px 11px; border-radius:20px;
 font-size:11px; font-weight:700; letter-spacing:.5px;}
.score-row {margin:12px 0;}
.score-label {display:flex; justify-content:space-between; color:var(--navy);
 font-size:13px; font-weight:600; margin-bottom:5px;}
.track {height:9px; background:#e5edf3; border-radius:9px; overflow:hidden;}
.fill {height:100%; border-radius:9px; background:#4b839b;}
.fill.winner {background:linear-gradient(90deg,#087f78,#38ada0);}
.metric-tile {background:white; border:1px solid var(--line); border-radius:13px;
 padding:15px 16px; height:100%;}
.metric-tile b {font-size:23px; color:var(--navy); display:block; margin-top:3px;}
.metric-tile span {font-size:12px; color:var(--muted);}
.footer-note {border-top:1px solid var(--line); margin-top:28px; padding-top:14px;
 color:var(--muted); font-size:12px;}
</style>
""", unsafe_allow_html=True)

SCENARIOS = {
    "Normal": {"type": "M", "air": 298.1, "process": 308.6, "speed": 1551, "torque": 42.8, "wear": 0},
    "HDF": {"type": "L", "air": 302.5, "process": 310.9, "speed": 1300, "torque": 55.0, "wear": 100},
    "OSF": {"type": "L", "air": 300.0, "process": 310.0, "speed": 1400, "torque": 65.0, "wear": 210},
    "PWF": {"type": "M", "air": 300.0, "process": 310.0, "speed": 1700, "torque": 60.0, "wear": 30},
}
LABELS = {"Normal": "Fonctionnement normal", "HDF": "Dissipation thermique",
          "PWF": "Puissance hors plage", "OSF": "Surcharge mécanique",
          "TWF": "Usure des pièces", "RNF": "Panne aléatoire"}
TEAMS = {"Normal": "Aucune intervention suggérée", "HDF": "Électricien",
         "PWF": "Électricien", "OSF": "Mécanicien et conduite",
         "TWF": "Mécanicien", "RNF": "Inspection générale"}
DESCRIPTIONS = {
    "Normal": "Le modèle privilégie le fonctionnement normal.",
    "HDF": "Le modèle associe ce relevé à une dissipation thermique insuffisante.",
    "PWF": "Le modèle associe ce relevé à une puissance hors plage.",
    "OSF": "Le modèle associe ce relevé à une surcharge mécanique.",
    "TWF": "Le modèle associe ce relevé à l’usure des pièces.",
    "RNF": "Cette classe est aléatoire dans le jeu de données et reste difficile à prévoir."
}

def apply_scenario():
    name = st.session_state["scenario"]
    if name in SCENARIOS:
        for key, value in SCENARIOS[name].items():
            st.session_state["input_" + key] = value

for key, value in SCENARIOS["Normal"].items():
    st.session_state.setdefault("input_" + key, value)
st.session_state.setdefault("history", [])
st.session_state.setdefault("result", None)

@st.cache_resource
def load_bundle(path, modified):
    return joblib.load(path)

def panel(kicker, title, subtitle):
    st.markdown(f'<div class="section-kicker">{kicker}</div>'
                f'<div class="panel-title">{title}</div>'
                f'<div class="subtle">{subtitle}</div>', unsafe_allow_html=True)

def tile(label, value, unit):
    st.markdown(f'<div class="metric-tile"><span>{label}</span><b>{value} '
                f'<small style="font-size:12px;font-weight:500">{unit}</small></b></div>',
                unsafe_allow_html=True)

def predict(bundle, values):
    delta = round(values["process"] - values["air"], 1)
    power = round(values["torque"] * 2 * math.pi * values["speed"] / 60, 2)
    fatigue = values["torque"] * values["wear"]
    row = pd.DataFrame([[
        {"L": 0, "M": 1, "H": 2}[values["type"]],
        values["air"], values["process"], values["speed"], values["torque"],
        values["wear"], delta, power, fatigue
    ]], columns=bundle["variables"])
    pipeline = bundle["pipeline"]
    probabilities = pipeline.predict_proba(row)[0]
    encoder = bundle["encodeur"]
    names = encoder.inverse_transform(pipeline.classes_.astype(int))
    scores = {str(name): float(p) for name, p in zip(names, probabilities)}
    label = max(scores, key=scores.get)
    return {"label": label, "scores": scores, "delta": delta, "power": power,
            "fatigue": fatigue, "inputs": dict(values),
            "time": datetime.now().strftime("%d/%m/%Y %H:%M:%S")}

st.sidebar.markdown("""
<div class="brand"><div class="logo">
<svg width="31" height="27" viewBox="0 0 32 28" aria-hidden="true">
<path d="M2 15h7l3-8 5 16 4-12 3 4h6" fill="none" stroke="#62d5c7"
 stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>
</svg></div><div><strong>Maintenance PFA</strong><small>Diagnostic industriel</small></div></div>
""", unsafe_allow_html=True)
page = st.sidebar.radio("Navigation", ["Diagnostic", "Historique", "À propos"])
st.sidebar.divider()
if page == "Diagnostic":
    st.sidebar.selectbox("Scénario de démonstration",
                         ["Personnalisé", *SCENARIOS], key="scenario",
                         on_change=apply_scenario,
                         help="Sélectionner un exemple préremplit le formulaire.")
st.sidebar.caption("Projet pédagogique · AI4I 2020")

st.markdown("""
<div class="hero"><div class="eyebrow">PFA / MAINTENANCE PRÉDICTIVE</div>
<h1>Diagnostic des motopompes</h1>
<p>Analyse des relevés capteurs et aide à l’orientation des interventions.</p></div>
""", unsafe_allow_html=True)

if page == "À propos":
    panel("À PROPOS", "Comprendre le diagnostic",
          "Une démonstration pédagogique de classification supervisée.")
    st.write("Le Random Forest utilise six mesures et trois indicateurs calculés : "
             "écart thermique, puissance et fatigue. Il propose l’une des six classes du projet.")
    st.info("AI4I 2020 est un jeu synthétique lié à l’usinage. Son utilisation pour des "
            "motopompes repose sur une analogie. Cette application ne valide pas un usage industriel réel.")
    st.write("Le modèle peut manquer des pannes et produire de fausses alertes. "
             "Les scores sont des probabilités produites par le modèle, sans garantie de calibration. "
             "Toute décision d’intervention doit être vérifiée par un technicien qualifié.")
    st.write("Les relevés saisis restent dans l’historique de cette session.")
elif page == "Historique":
    panel("SESSION", "Historique des diagnostics", "Les résultats de cette session sont conservés ici.")
    if not st.session_state.history:
        st.info("Aucun diagnostic enregistré pour cette session.")
    else:
        historique = pd.DataFrame(st.session_state.history)
        st.dataframe(historique, use_container_width=True, hide_index=True)
        st.download_button("Exporter l’historique CSV", historique.to_csv(index=False).encode("utf-8-sig"),
                           file_name="historique_diagnostics.csv", mime="text/csv")
        if st.button("Effacer l’historique de session"):
            st.session_state.history = []
            st.session_state.result = None
            st.rerun()
else:
    if not MODEL_PATH.is_file():
        st.error("Modèle introuvable dans models/modele_final.joblib.")
        st.stop()
    bundle = load_bundle(str(MODEL_PATH), MODEL_PATH.stat().st_mtime_ns)
    panel("01 / SAISIE", "Relevé des capteurs", "Renseigner les six mesures de la motopompe.")
    with st.form("releve"):
        col1, col2, col3 = st.columns(3)
        with col1:
            st.selectbox("Type de motopompe", ["L", "M", "H"], key="input_type")
            st.number_input("Température de l’air (K)", min_value=200.0, max_value=500.0,
                            step=0.1, format="%.1f", key="input_air")
        with col2:
            st.number_input("Température du procédé (K)", min_value=200.0, max_value=500.0,
                            step=0.1, format="%.1f", key="input_process")
            st.number_input("Vitesse (tr/min)", min_value=0, max_value=5000,
                            step=10, key="input_speed")
        with col3:
            st.number_input("Couple (N·m)", min_value=0.0, max_value=200.0,
                            step=0.1, format="%.1f", key="input_torque")
            st.number_input("Usure (min)", min_value=0, max_value=1000, step=1, key="input_wear")
        submitted = st.form_submit_button("Analyser le relevé", type="primary", use_container_width=True)
    if submitted:
        values = {k: st.session_state["input_" + k] for k in SCENARIOS["Normal"]}
        try:
            with st.spinner("Analyse du relevé…"):
                result = predict(bundle, values)
            st.session_state.result = result
            st.session_state.history.insert(0, {
                "Date": result["time"], "Type": values["type"], "Diagnostic": result["label"],
                "Score maximal": round(100 * max(result["scores"].values()), 1),
                "Équipe suggérée": TEAMS[result["label"]]})
        except Exception as exc:
            st.error(f"Analyse impossible : {exc}")
    result = st.session_state.result
    if result:
        panel("02 / RÉSULTAT", "Diagnostic du dernier relevé", "Résultat calculé à " + result["time"])
        label = result["label"]
        color = "#087f78" if label == "Normal" else "#a85c12"
        bg = "#d9f2ec" if label == "Normal" else "#fff0d9"
        st.markdown(f"""<div class="result">
        <span class="pill" style="color:{color};background:{bg}">{html.escape(label)}</span>
        <h2>{html.escape(LABELS[label])}</h2>
        <div class="subtle">{html.escape(DESCRIPTIONS[label])}</div>
        <p style="margin:12px 0 0;color:#12283f"><b>Équipe suggérée</b> · {html.escape(TEAMS[label])}</p>
        </div>""", unsafe_allow_html=True)
        v = result["inputs"]
        if not (295.3 <= v["air"] <= 304.5 and 305.7 <= v["process"] <= 313.8
                and 1168 <= v["speed"] <= 2886 and 3.8 <= v["torque"] <= 76.6
                and 0 <= v["wear"] <= 251):
            st.warning("Certaines mesures sont hors des plages observées dans les données d’entraînement. Le résultat est moins fiable.")
        m1, m2, m3 = st.columns(3)
        with m1: tile("Écart thermique", f'{result["delta"]:.1f}', "K")
        with m2: tile("Puissance", f'{result["power"]:,.1f}'.replace(",", " "), "W")
        with m3: tile("Fatigue", f'{result["fatigue"]:,.1f}'.replace(",", " "), "N·m·min")
        st.write("")
        panel("03 / DÉTAIL", "Scores par classe", "Scores du modèle, exprimés en pourcentage.")
        rows = []
        for name, score in sorted(result["scores"].items(), key=lambda item: -item[1]):
            pct = max(0, min(100, score * 100))
            cls = "fill winner" if name == label else "fill"
            rows.append(f'<div class="score-row"><div class="score-label"><span>{name} · {LABELS[name]}</span>'
                        f'<span>{pct:.1f} %</span></div><div class="track">'
                        f'<div class="{cls}" style="width:{pct:.2f}%"></div></div></div>')
        st.markdown('<div class="result">' + "".join(rows) + "</div>", unsafe_allow_html=True)
        with st.expander("Voir les mesures analysées"):
            st.json(result["inputs"])
    else:
        st.info("Lancez une analyse pour afficher le diagnostic et les scores par classe.")

st.markdown('<div class="footer-note">Démonstration pédagogique · Les scores ne sont pas des garanties. '
            'Toute intervention doit être validée par un technicien qualifié.</div>', unsafe_allow_html=True)

