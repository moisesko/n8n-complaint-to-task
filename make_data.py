"""Creates sample_complaints.json: invented requests to send to the webhook after importing the workflow."""
import json
import random
from pathlib import Path

MESSAGES = [
    "The shower only gives cold water.",
    "Nobody changed the towels today.",
    "I cannot open the front door with my code.",
    "",  # empty on purpose: it has to reach a person
]


def build(folder=Path(__file__).parent, seed=17):
    rnd = random.Random(seed)
    complaints = [{"reservation": f"R{1001 + i}", "room": rnd.choice([101, 102, 201, 202]), "message": message}
                  for i, message in enumerate(MESSAGES)]
    (folder / "sample_complaints.json").write_text(json.dumps(complaints, indent=1))


if __name__ == "__main__":
    build()
    print("sample_complaints.json created")
