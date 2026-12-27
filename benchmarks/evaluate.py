import json

import requests

with open("benchmarks/questions.jsonl", encoding="utf-8") as file:
    cases = [json.loads(line) for line in file if line.strip()]

found, reciprocal = 0, 0.0
for case in cases:
    response = requests.post(
        "http://127.0.0.1:8000/search", json={"question": case["question"]}, timeout=60
    )
    response.raise_for_status()
    for rank, hit in enumerate(response.json()["results"], start=1):
        if case["expected"].lower() in hit["text"].lower():
            found += 1
            reciprocal += 1 / rank
            break
    else:
        print("Missed:", case["question"])

print(f"Recall@5: {found / len(cases):.2f}")
print(f"MRR: {reciprocal / len(cases):.2f}")