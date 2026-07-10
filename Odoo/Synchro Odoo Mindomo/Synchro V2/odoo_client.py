import requests

from config import ODOO_URL
from config import ODOO_API_KEY


class OdooClient:

    def __init__(self):

        self.base_url = ODOO_URL.rstrip("/")

        self.headers = {
            "Authorization": f"Bearer {ODOO_API_KEY}",
            "Content-Type": "application/json"
        }

    def call(self, model, method, payload=None):

        if payload is None:
            payload = {}

        url = f"{self.base_url}/json/2/{model}/{method}"

        response = requests.post(
            url,
            json=payload,
            headers=self.headers,
            timeout=60
        )

        response.raise_for_status()

        return response.json()

    def get_projects(self):

        return self.call(
            "project.project",
            "search_read",
            {
                "domain": [
                    ["active", "=", True],
                    ["partner_id", "!=", False]
                ],
                "fields": [
                    "id",
                    "name",
                    "partner_id",
                    "write_date"
                ]
            }
        )

    def get_tasks(self, project_id):

        return self.call(
            "project.task",
            "search_read",
            {
                "domain": [
                    ["project_id", "=", project_id],
                    ["active", "=", True]
                ],
                "fields": [
                    "id",
                    "name",
                    "stage_id",
                    "date_deadline",
                    "write_date"
                ]
            }
        )