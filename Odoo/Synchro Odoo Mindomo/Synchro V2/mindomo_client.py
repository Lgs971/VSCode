import requests

from config import (
    MINDOMO_API_KEY,
    MINDOMO_FOLDER_ID
)


class MindomoClient:

    BASE_URL = "https://www.mindomo.com/api/v1"

    def __init__(self):

        self.headers = {
            "Authorization": f"Bearer {MINDOMO_API_KEY}"
        }

    def get_diagrams(self):

        r = requests.get(
            f"{self.BASE_URL}/diagrams",
            headers=self.headers,
            timeout=60
        )
       
        r.raise_for_status()

        return r.json()

    def get_diagram(self, diagram_id):

        r = requests.get(
            f"{self.BASE_URL}/diagrams/{diagram_id}",
            headers=self.headers,
            timeout=60
        )

        r.raise_for_status()

        return r.json()

    def delete_diagram(self, diagram_id):

        r = requests.delete(
            f"{self.BASE_URL}/diagrams/{diagram_id}",
            headers=self.headers,
            timeout=60
        )

        r.raise_for_status()

    def import_opml(self, filepath):

        params = {}

        if MINDOMO_FOLDER_ID:
            params["folderId"] = MINDOMO_FOLDER_ID

        with open(filepath, "rb") as f:

            files = {
                "file": (
                    filepath,
                    f,
                    "text/x-opml"
                )
            }

            r = requests.post(
                f"{self.BASE_URL}/diagrams/import",
                headers=self.headers,
                params=params,
                files=files,
                timeout=120
            )

        r.raise_for_status()

        return r.json()