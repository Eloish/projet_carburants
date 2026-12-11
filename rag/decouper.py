"""Découpe les documents extraits en chunks de taille fixe, avec leurs métadonnées."""

import csv
import io
from collections import Counter

from extraire import extraire_html, extraire_pdf, lire_s3, nettoyer

TAILLE = 350          # nombre maximal de caractères par chunk
CHEVAUCHEMENT = 70   # caractères repris du chunk précédent
TAILLE_MIN = 50       # en dessous, le morceau est ignoré (numéro de page seul, etc.)

def decouper(texte: str, taille: int = TAILLE, chevauchement: int = CHEVAUCHEMENT) -> list[str]:
    """Coupe le texte en morceaux d'au plus `taille` caractères, sans couper les mots."""
    morceaux = []
    debut = 0
    while debut < len(texte):
        fin = min(debut + taille, len(texte))
        if fin < len(texte):
            espace = texte.rfind(" ", debut, fin)
            if espace > debut:
                fin = espace
        morceaux.append(texte[debut:fin].strip())
        if fin == len(texte):
            break
        reprise = texte.find(" ", fin - chevauchement, fin)
        debut = reprise + 1 if reprise != -1 else fin
    return morceaux
def construire_chunks() -> list[dict]:
    """Extrait, nettoie et découpe chaque document du corpus."""
    sources = csv.DictReader(io.StringIO(lire_s3("sources.csv").decode("utf-8")))
    chunks = []
    for doc in sources:
        contenu = lire_s3(doc["fichier"])
        if doc["fichier"].endswith(".pdf"):
            pages = extraire_pdf(contenu)
        else:
            pages = extraire_html(contenu)

        for num_page, page in enumerate(pages, start=1):
            for morceau in decouper(nettoyer(page)):
                if len(morceau) >= TAILLE_MIN:
                    chunks.append({**doc, "page": num_page, "contenu": morceau})
    return chunks
if __name__ == "__main__":
    from sentence_transformers import SentenceTransformer

    chunks = construire_chunks()
    print(f"{len(chunks)} chunks au total")
    for fichier, nb in Counter(c["fichier"] for c in chunks).items():
        print(f"  {nb:4d}  {fichier}")

    print("\nExemple de chunk :")
    exemple = chunks[len(chunks) // 2]
    print(f"[{exemple['source']}, page {exemple['page']}]")
    print(exemple["contenu"])

    modele = SentenceTransformer("paraphrase-multilingual-mpnet-base-v2")
    limite = modele.max_seq_length
    nb_tokens = [len(modele.tokenizer(c["contenu"])["input_ids"]) for c in chunks]
    trop_longs = sum(n > limite for n in nb_tokens)
    print(f"\nLimite du modèle : {limite} tokens")
    print(f"Chunk le plus long : {max(nb_tokens)} tokens")
    print(f"Chunks tronqués : {trop_longs} sur {len(chunks)}")