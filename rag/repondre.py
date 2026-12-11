"""Répond à une question à partir des chunks retrouvés dans rag_chunks (RAG complet)."""

from llm import ask_llm
from rechercher import elargir, rechercher

CONSIGNES = """Tu es un assistant spécialisé dans les prix des carburants en France.
Règles à respecter strictement :
1. Réponds en français, uniquement avec des informations écrites explicitement dans les extraits.
2. N'ajoute aucune explication, déduction ou connaissance personnelle, même si elle te semble évidente.
3. Après chaque information, indique le numéro de l'extrait entre crochets droits, par exemple [2].
4. Si les extraits donnent des chiffres à des dates différentes, donne le plus récent en précisant sa date.
5. Si un extrait est ancien, précise sa date.
6. Si les extraits ne permettent pas de répondre, ou seulement en partie, dis-le clairement."""


def formater_extraits(chunks: list[dict]) -> str:
    """Transforme les chunks (élargis à leurs voisins) en texte numéroté [1], [2]... avec leur source."""
    blocs = []
    for i, c in enumerate(chunks, start=1):
        date = c["date_doc"].isoformat() if c["date_doc"] else "date inconnue"
        entete = f"[{i}] {c['source']} – {c['titre']} ({date}, page {c['page']})"
        blocs.append(f"{entete}\n{elargir(c)}")
    return "\n\n".join(blocs)


def repondre(question: str, k: int = 5) -> tuple[str, list[dict]]:
    """Recherche les k meilleurs chunks, puis demande au LLM de répondre à partir d'eux."""
    chunks = rechercher(question, k)
    messages = [
        {"role": "system", "content": CONSIGNES},
        {"role": "user", "content": f"Extraits :\n\n{formater_extraits(chunks)}\n\nQuestion : {question}"},
    ]
    return ask_llm(messages), chunks


if __name__ == "__main__":
    questions = [
        "Pourquoi le carburant est-il plus cher sur l'autoroute ?",
        "Quelle est la part des taxes dans le prix du gazole ?",
        "Quel est le prix du gazole à Marseille aujourd'hui ?",
    ]
    for question in questions:
        reponse, chunks = repondre(question)
        print(f"\n### {question}\n{reponse}\n\nSources :")
        for i, c in enumerate(chunks, start=1):
            print(f"  [{i}] {c['source']}, {c['date_doc']}, page {c['page']}")