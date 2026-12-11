"""Outils que l'agent peut appeler. Chaque outil est une fonction Python qui renvoie un dictionnaire."""

from sqlalchemy import text

from indexer import get_engine

engine = get_engine()

CARBURANTS = ["gazole", "sp95", "sp98", "e10", "e85", "gplc"]


def prix_carburant(ville: str, carburant: str) -> dict:
    """Prix moyen, minimum et maximum d'un carburant dans une ville, au dernier relevé."""
    carburant = carburant.lower()
    if carburant not in CARBURANTS:
        return {"erreur": f"Carburant inconnu : {carburant}. Valeurs possibles : {', '.join(CARBURANTS)}."}

    requete = text("""
        SELECT ROUND(AVG(prix)::numeric, 3) AS prix_moyen,
               MIN(prix) AS prix_min,
               MAX(prix) AS prix_max,
               COUNT(*) AS nb_stations,
               MAX(snapshot_date) AS date_releve
        FROM gold.gold_stations_prices
        WHERE ville ILIKE :ville
          AND carburant = :carburant
          AND snapshot_date = (SELECT MAX(snapshot_date) FROM gold.gold_stations_prices)
    """)
    with engine.connect() as conn:
        r = conn.execute(requete, {"ville": f"{ville}%", "carburant": carburant}).mappings().one()

    if r["nb_stations"] == 0:
        return {"erreur": f"Aucune station trouvée pour {ville} ({carburant}) au dernier relevé."}

    return {
        "ville": ville,
        "carburant": carburant,
        "prix_moyen": float(r["prix_moyen"]),
        "prix_min": r["prix_min"],
        "prix_max": r["prix_max"],
        "nb_stations": r["nb_stations"],
        "date_releve": r["date_releve"].isoformat(),
    }


if __name__ == "__main__":
    tests = [
        ("Marseille", "gazole"),
        ("Marseille", "Gazole"),
        ("Lyon", "sp98"),
        ("Marseille", "kérosène"),
        ("Atlantis", "gazole"),
    ]
    for ville, carburant in tests:
        print(f"{ville} / {carburant} -> {prix_carburant(ville, carburant)}")