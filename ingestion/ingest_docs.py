"""Télécharge les documents du corpus RAG et les dépose bruts sur S3, sous docs/raw/."""

import csv
import io
import logging

import boto3

from ingest import BUCKET_NAME, build_session

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger(__name__)

PREFIXE = "docs/raw/"
REQUEST_TIMEOUT = 60

DOCUMENTS = [
    {
        "fichier": "01_structuration_prix.html",
        "titre": "Structuration des prix de l'essence et du gazole en France",
        "source": "Connaissance des Énergies",
        "date": "2026-08-31",
        "url": "https://www.connaissancedesenergies.org/fiche-pedagogique/structuration-des-prix-de-l-essence-et-du-gazole-france",
    },
    {
        "fichier": "02_question_an_5303.pdf",
        "titre": "Question écrite n° 5303 et réponse du gouvernement",
        "source": "Assemblée nationale",
        "date": "2025-05-20",
        "url": "https://www.assemblee-nationale.fr/dyn/17/questions/QANR5L17QE5303.pdf",
    },
    {
        "fichier": "03_ieseg_hausse_prix.pdf",
        "titre": "Qui bénéficie de la hausse des prix des carburants en France ?",
        "source": "IÉSEG School of Management",
        "date": "2026-05-12",
        "url": "https://insights.ieseg.fr/wp-content/uploads/2026/05/Qui-beneficie-de-la-hausse-des-prix-des-carburants-en-France.pdf",
    },
    {
        "fichier": "04_art_avis_autoroute.pdf",
        "titre": "Avis n° 2026-018 sur une aire de service de l'A89",
        "source": "Autorité de régulation des transports",
        "date": "2026-02-18",
        "url": "https://www.autorite-transports.fr/wp-content/uploads/2026/03/avis-n-2026-018_vnc.pdf",
    },
    {
        "fichier": "05_clcv_departements.pdf",
        "titre": "Étude de la CLCV sur les prix à la pompe par département",
        "source": "CLCV",
        "date": "2012-07-01",
        "url": "https://banquedesterritoires.fr/sites/default/files/ra/L%27%C3%A9tude%20de%20la%20CLCV%20sur%20les%20prix%20%C3%A0%20la%20pompe%20par%20d%C3%A9partements.pdf",
    },
    {
        "fichier": "06_totalenergies_composition.html",
        "titre": "Composition du prix des carburants",
        "source": "TotalEnergies",
        "date": "2026-09-11",
        "url": "https://services.totalenergies.fr/mes-deplacements/tout-savoir-sur-les-carburants-total/composition-prix-carburants",
    },
    {
        "fichier": "07_datagouv_flux_instantane.html",
        "titre": "Prix des carburants en France – Flux instantané v2",
        "source": "data.gouv.fr",
        "date": "",
        "url": "https://www.data.gouv.fr/datasets/prix-des-carburants-en-france-flux-instantane-v2-amelioree/informations",
    },
        {
        "fichier": "08_question_an_13717_autoroutes.pdf",
        "titre": "Question écrite n° 13717 : prix des carburants sur les autoroutes",
        "source": "Assemblée nationale",
        "date": "2013-05-21",
        "url": "https://www.assemblee-nationale.fr/dyn/14/questions/QANR5L14QE13717.pdf",
    },
    {
        "fichier": "09_clcv_carburants_autoroutes.pdf",
        "titre": "Dossier de presse CLCV : les prix des carburants sur autoroute",
        "source": "CLCV",
        "date": "2014-07-01",
        "url": "https://www.clcv.org/storage/app/media/energie/DP-carburants-autoroutes.pdf",
    },
]


def ingest_document(doc: dict, session, s3) -> None:
    """Télécharge un document et le dépose tel quel sur S3."""
    response = session.get(
        doc["url"], headers={"User-Agent": "Mozilla/5.0"}, timeout=REQUEST_TIMEOUT
    )
    response.raise_for_status()
    key = PREFIXE + doc["fichier"]
    s3.put_object(Bucket=BUCKET_NAME, Key=key, Body=response.content)
    log.info("OK s3://%s/%s (%d Ko)", BUCKET_NAME, key, len(response.content) // 1024)


def main() -> None:
    session = build_session()
    s3 = boto3.client("s3")
    echecs = []

    for doc in DOCUMENTS:
        try:
            ingest_document(doc, session, s3)
        except Exception as erreur:
            log.error("ÉCHEC %s : %s", doc["fichier"], erreur)
            echecs.append(doc["fichier"])

    tampon = io.StringIO()
    writer = csv.DictWriter(tampon, fieldnames=["fichier", "titre", "source", "date", "url"])
    writer.writeheader()
    writer.writerows(DOCUMENTS)
    s3.put_object(Bucket=BUCKET_NAME, Key=PREFIXE + "sources.csv",
                  Body=tampon.getvalue().encode("utf-8"), ContentType="text/csv")
    log.info("sources.csv envoyé")

    if echecs:
        raise SystemExit(f"{len(echecs)} document(s) en échec : {', '.join(echecs)}")


if __name__ == "__main__":
    main()