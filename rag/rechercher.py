"""Retrouve les chunks les plus proches d'une question dans la table rag_chunks."""

from sentence_transformers import SentenceTransformer
from sqlalchemy import text

from indexer import MODELE, get_engine

modele = SentenceTransformer(MODELE)
engine = get_engine()


def rechercher(question: str, k: int = 5) -> list[dict]:
    """Retourne les k chunks les plus proches de la question, du plus proche au moins proche."""
    vecteur = modele.encode(question, normalize_embeddings=True)
    requete = text("""
        SELECT id, fichier, source, titre, date_doc, page, contenu,
               embedding <=> CAST(:q AS vector) AS distance
        FROM rag_chunks
        ORDER BY distance
        LIMIT :k
    """)
    with engine.connect() as conn:
        lignes = conn.execute(requete, {"q": str(vecteur.tolist()), "k": k}).mappings().all()
    return [dict(ligne) for ligne in lignes]


def elargir(chunk: dict, fenetre: int = 1) -> str:
    """Retourne le texte du chunk entouré de ses voisins (avant et après) dans le même document."""
    requete = text("""
        SELECT contenu FROM rag_chunks
        WHERE fichier = :fichier AND id BETWEEN :debut AND :fin
        ORDER BY id
    """)
    params = {
        "fichier": chunk["fichier"],
        "debut": chunk["id"] - fenetre,
        "fin": chunk["id"] + fenetre,
    }
    with engine.connect() as conn:
        textes = conn.execute(requete, params).scalars().all()
    return "\n".join(textes)


if __name__ == "__main__":
    questions = [
        "Pourquoi le carburant est-il plus cher sur l'autoroute ?",
        "Quelle est la part des taxes dans le prix du gazole ?",
        "Qui profite de la hausse des prix des carburants ?",
    ]
    for question in questions:
        print(f"\n### {question}")
        for rang, r in enumerate(rechercher(question, k=3), start=1):
            print(f"{rang}. [{r['distance']:.3f}] {r['source']}, page {r['page']}")
            print(f"   {r['contenu'][:150]}...")