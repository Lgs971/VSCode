from dotenv import load_dotenv
import os

load_dotenv()

ODOO_URL = os.getenv("ODOO_URL")
ODOO_API_KEY = os.getenv("ODOO_API_KEY")

MINDOMO_API_KEY = os.getenv("MINDOMO_API_KEY")
MINDOMO_FOLDER_ID = None
STATE_FILE = "sync_state.json"