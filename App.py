"""Interface web de l'assistant prix des carburants (Streamlit)."""
import sys
from pathlib import Path
import streamlit as st

sys.path.append(str(Path(__file__).parent / "rag"))


from agent import agent

st.set_page_config(page_title="Assistant carburants", page_icon="⛽")
st.title("Assistant prix des carburants")
st.caption(
    "Prix relevés dans les stations (base mise à jour chaque jour) "
    "et documents explicatifs (taxes, autoroutes, formation des prix), avec leurs sources."
)

if "historique" not in st.session_state:
    st.session_state.historique = []


def afficher_outils(outils: list) -> None:
    """Affiche, repliés, les outils que l'agent a appelés pour répondre."""
    if outils:
        with st.expander("Outils utilisés"):
            for o in outils:
                st.code(f"{o['outil']}({o['arguments']})")


for message in st.session_state.historique:
    with st.chat_message(message["role"]):
        st.markdown(message["contenu"])
        afficher_outils(message.get("outils", []))

question = st.chat_input("Pose ta question, par exemple : prix du gazole à Marseille ?")

if question:
    st.session_state.historique.append({"role": "user", "contenu": question})
    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):
        trace = []
        with st.spinner("Recherche en cours…"):
            reponse = agent(question, trace=trace)
        st.markdown(reponse)
        afficher_outils(trace)

    st.session_state.historique.append({"role": "assistant", "contenu": reponse, "outils": trace})