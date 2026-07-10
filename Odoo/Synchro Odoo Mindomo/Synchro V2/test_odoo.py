# test_odoo.py

from odoo_client import OdooClient

o = OdooClient()

projects = o.get_projects()

print(projects)