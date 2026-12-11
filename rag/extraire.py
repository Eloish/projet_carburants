"""Lit les documents bruts du corpus depuis S3 et en extrait le texte, page par page."""

import csv
import io
import os
import re

import boto3
from bs4 import BeautifulSoup
from dotenv import load_dotenv
from pypdf import PdfReader

load_dotenv()

BUCKET_NAME = os.getenv("BUCKET_NAME")
PREFIXE = "docs/raw/"
s3 = boto3.client("s3")


def lire_s3(fichier: str) -> bytes:
    """Récupère le contenu brut d'un fichier de docs/raw/ sur S3."""
    objet = s3.get_object(Bucket=BUCKET_NAME, Key=PREFIXE + fichier)
    return objet["Body"].read()


def extraire_pdf(contenu: bytes) -> list[str]:
    """Retourne le texte de chaque page du PDF (une chaîne par page)."""
    lecteur = PdfReader(io.BytesIO(contenu))
    return [page.extract_text() or "" for page in lecteur.pages]


def extraire_html(contenu: bytes) -> list[str]:
    """Retourne le texte de l'article (titres, paragraphes, listes), une ligne par bloc."""
    soup = BeautifulSoup(contenu, "html.parser")
    for balise in soup(["script", "style", "nav", "header", "footer", "aside", "form"]):
        balise.decompose()

    zone = soup.find("main") or soup.find("article") or soup
    blocs = zone.find_all(["h1", "h2", "h3", "p", "li"])
    lignes = [b.get_text(" ", strip=True) for b in blocs]
    return ["\n".join(l for l in lignes if l)]


def nettoyer(texte: str) -> str:
    """Supprime les espaces superflus et les lignes vides en trop."""
    texte = re.sub(r"[ \t]+", " ", texte)
    texte = re.sub(r" *\n *", "\n", texte)
    texte = re.sub(r"\n{3,}", "\n\n", texte)
    return texte.strip()


if __name__ == "__main__":
    sources = csv.DictReader(io.StringIO(lire_s3("sources.csv").decode("utf-8")))

    for doc in sources:
        contenu = lire_s3(doc["fichier"])
        if doc["fichier"].endswith(".pdf"):
            pages = extraire_pdf(contenu)
        else:
            pages = extraire_html(contenu)

        pages = [nettoyer(p) for p in pages]

        total = sum(len(p) for p in pages)
        print(f"\n=== {doc['fichier']} : {len(pages)} page(s), {total} caractères")
        print(pages[0][:300])