"""Agent : un LLM qui choisit lui-même entre la base de prix (SQL) et les documents (RAG)."""

import json
import os

from llm import client
from outils import CARBURANTS, prix_carburant
from repondre import formater_extraits
from rechercher import rechercher

CONSIGNES = """Tu es un assistant sur les prix des carburants en France. Tu disposes de deux outils :
- prix_carburant : prix réels relevés dans les stations (base de données mise à jour régulièrement) ;
- rechercher_documents : documents explicatifs (taxes, autoroutes, formation des prix...).
Choisis l'outil adapté à la question, ou utilise les deux si nécessaire.
Règles à respecter strictement :
1. Réponds en français, uniquement avec des informations écrites explicitement dans les résultats des outils.
2. N'ajoute aucun exemple, aucune explication ni déduction personnelle, même si elle te semble évidente.
   Ne transforme pas un chiffre en un autre : un écart de prix n'est pas une marge.
3. Pour les prix, précise toujours la date du relevé.
4. Pour les documents, cite les extraits avec [n] et précise leur date.
5. Quand tu compares des prix, donne l'écart en centimes ; s'il est inférieur à 1 centime,
   dis que les prix sont quasiment identiques.
6. Si les résultats ne permettent pas de répondre, ou seulement en partie, dis-le clairement."""

OUTILS = [
    {
        "type": "function",
        "function": {
            "name": "prix_carburant",
            "description": "Prix moyen, minimum et maximum d'un carburant dans une ville française, au dernier relevé de la base.",
            "parameters": {
                "type": "object",
                "properties": {
                    "ville": {"type": "string", "description": "Nom de la ville, par exemple Marseille"},
                    "carburant": {"type": "string", "enum": CARBURANTS},
                },
                "required": ["ville", "carburant"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "rechercher_documents",
            "description": "Recherche dans des documents explicatifs sur les prix des carburants : taxes, marges, autoroutes, écarts entre régions.",
            "parameters": {
                "type": "object",
                "properties": {
                    "question": {"type": "string", "description": "La question à chercher dans les documents"},
                },
                "required": ["question"],
            },
        },
    },
]


def rechercher_documents(question: str) -> dict:
    """Outil RAG : renvoie les 5 meilleurs extraits (élargis à leurs voisins), numérotés et sourcés."""
    return {"extraits": formater_extraits(rechercher(question, k=5))}


FONCTIONS = {"prix_carburant": prix_carburant, "rechercher_documents": rechercher_documents}


def executer_outil(nom: str, arguments: str) -> dict:
    """Exécute l'outil demandé par le LLM ; renvoie une erreur lisible au lieu de planter."""
    try:
        return FONCTIONS[nom](**json.loads(arguments))
    except Exception as erreur:
        return {"erreur": f"Échec de l'outil {nom} : {erreur}"}


def agent(question: str, max_tours: int = 5, trace: list | None = None) -> str:
    """Boucle : le LLM demande des outils, on les exécute, jusqu'à ce qu'il donne sa réponse finale.

    Si une liste `trace` est fournie, chaque outil appelé y est ajouté (pour l'afficher dans l'interface).
    """
    messages = [
        {"role": "system", "content": CONSIGNES},
        {"role": "user", "content": question},
    ]
    for _ in range(max_tours):
        reponse = client.chat.completions.create(
            model=os.getenv("LLM_MODEL"),
            messages=messages,
            tools=OUTILS,
            temperature=0.2,
        )
        message = reponse.choices[0].message

        if not message.tool_calls:
            return message.content

        messages.append({
            "role": "assistant",
            "content": message.content or "",
            "tool_calls": [appel.model_dump(exclude_none=True) for appel in message.tool_calls],
        })
        for appel in message.tool_calls:
            print(f"  -> {appel.function.name}({appel.function.arguments})")
            if trace is not None:
                trace.append({"outil": appel.function.name, "arguments": appel.function.arguments})
            resultat = executer_outil(appel.function.name, appel.function.arguments)
            messages.append({
                "role": "tool",
                "tool_call_id": appel.id,
                "content": json.dumps(resultat, ensure_ascii=False, default=str),
            })

    return "Je n'ai pas réussi à répondre en un nombre raisonnable d'étapes."


if __name__ == "__main__":
    import sys

    if "--test" in sys.argv:
        questions = [
            "Quel est le prix du gazole à Marseille ?",
            "Pourquoi le carburant est-il plus cher sur l'autoroute ?",
            "Le SP98 est-il plus cher à Marseille qu'à Lyon ?",
            "Bonjour, que sais-tu faire ?",
        ]
        for question in questions:
            print(f"\n### {question}")
            print(agent(question))
    else:
        print("Assistant prix des carburants. Tape 'q' pour quitter.")
        while True:
            question = input("\nVous : ").strip()
            if question.lower() in {"q", "quit", "exit"}:
                break
            if question:
                print(f"\nAssistant : {agent(question)}")