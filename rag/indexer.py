"""Calcule l'embedding de chaque chunk et (ré)écrit la table rag_chunks dans PostgreSQL."""

import os

from dotenv import load_dotenv
from sentence_transformers import SentenceTransformer
from sqlalchemy import create_engine, text

from decouper import construire_chunks

load_dotenv()

MODELE = "paraphrase-multilingual-mpnet-base-v2"


def get_engine():
    """Même logique que load.py : DB_URL, ou bien DB_USER / DB_PASSWORD / DB_NAME."""
    if os.getenv("DB_URL"):
        return create_engine(os.getenv("DB_URL"))
    user, password, name = os.getenv("DB_USER"), os.getenv("DB_PASSWORD"), os.getenv("DB_NAME")
    host, port = os.getenv("DB_HOST", "localhost"), os.getenv("DB_PORT", "5432")
    return create_engine(f"postgresql+psycopg2://{user}:{password}@{host}:{port}/{name}")

def calculer_embeddings(chunks: list[dict]) -> list:
    modele = SentenceTransformer(MODELE)
    textes = [c["contenu"] for c in chunks]
    return modele.encode(textes, show_progress_bar=True, normalize_embeddings=True)

def enregistrer(engine, chunks: list[dict], vecteurs) -> None:
    lignes = [
        {
            "fichier": c["fichier"],
            "titre": c["titre"],
            "source": c["source"],
            "date_doc": c["date"] or None,
            "url": c["url"],
            "page": c["page"],
            "contenu": c["contenu"],
            "embedding": str(v.tolist()),
        }
        for c, v in zip(chunks, vecteurs)
    ]
    with engine.begin() as conn:
        conn.execute(text("TRUNCATE rag_chunks RESTART IDENTITY"))
        conn.execute(
            text("""
                INSERT INTO rag_chunks (fichier, titre, source, date_doc, url, page, contenu, embedding)
                VALUES (:fichier, :titre, :source, :date_doc, :url, :page, :contenu,
                        CAST(:embedding AS vector))
            """),
            lignes,
        )
def main() -> None:
    chunks = construire_chunks()
    print(f"{len(chunks)} chunks à indexer")
    vecteurs = calculer_embeddings(chunks)
    enregistrer(get_engine(), chunks, vecteurs)
    print("Indexation terminée.")


if __name__ == "__main__":
    main()