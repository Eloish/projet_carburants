from sentence_transformers import SentenceTransformer
from sentence_transformers import util


modele = SentenceTransformer("paraphrase-multilingual-mpnet-base-v2")

phrases = [
    "Le gazole augmente",
    "Hausse du prix du diesel",
    "Recette de tarte aux pommes",
    "Le prix du gazole augmente",
    "Le prix du diesel augmente",
]

vecteurs = modele.encode(phrases)
print(vecteurs.shape)

similarites = util.cos_sim(vecteurs, vecteurs)

for i in range(len(phrases)):
    for j in range(i + 1, len(phrases)):
        score = similarites[i][j].item()
        print(f"{score:.2f}  {phrases[i]}  <->  {phrases[j]}")