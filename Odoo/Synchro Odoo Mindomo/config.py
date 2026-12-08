"""
config.py
---------
Identifiants Odoo et Mindomo, centralisés ici pour ne plus jamais avoir
à les ressaisir quand le script principal est mis à jour.

Ce fichier contient des secrets (clé API, token) : ne le partage pas et
ne le commite pas sur un dépôt Git public. Ajoute-le à ton .gitignore.
"""

# ---------------------------------------------------------------------------
# ODOO
# ---------------------------------------------------------------------------
ODOO_URL = "https://caraibe.odoo.com"
ODOO_DB = "caraibe"
ODOO_USERNAME = "lgsconsulting@lgsgroup.fr"
ODOO_API_KEY = "ec3be7ac96b7877c120f496f4f6b34568297829b"

# ---------------------------------------------------------------------------
# MINDOMO
# ---------------------------------------------------------------------------
MINDOMO_TOKEN = "PidWDKKekP-XAB_jfBME6ETdQTS7iG4YNMrf-qkVxIQ"
MINDOMO_FOLDER_ID = None  # Optionnel : ID d'un dossier Mindomo cible, sinon racine
