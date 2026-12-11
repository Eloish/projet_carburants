from llm import ask_llm

messages = [
    {"role": "system", "content": "Tu réponds en français, en deux phrases maximum."},
    {"role": "user", "content": "Pourquoi le gazole est-il plus cher sur autoroute ?"},
]

print(ask_llm(messages))