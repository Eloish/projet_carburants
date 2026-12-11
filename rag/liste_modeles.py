from llm import client

for modele in client.models.list():
    print(modele.id)