from opml_builder import build_opml

tasks = [
    {
        "id": 1,
        "name": "Analyse",
        "stage_id": [1, "En cours"],
        "date_deadline": "2026-07-31"
    },
    {
        "id": 2,
        "name": "Développement",
        "stage_id": [2, "À faire"],
        "date_deadline": "2026-08-15"
    }
]

build_opml(
    "Projet Test",
    tasks,
    "test.opml"
)

print("OPML généré")