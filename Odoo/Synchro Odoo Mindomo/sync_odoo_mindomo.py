"""
sync_odoo_mindomo_v2.py
------------------------
Synchronisation bidirectionnelle Odoo <-> Mindomo, un diagramme par projet.

Principes :
- 1 diagramme Mindomo par projet Odoo (projets liés à un client uniquement)
- Un fichier local "sync_state.json" fait le lien projet <-> diagramme,
  et mémorise l'état de chaque tâche pour détecter les changements.
- Les tâches supprimées d'un côté sont SUPPRIMÉES de l'autre également :
    - Odoo   -> tentative de suppression réelle (unlink) ; si Odoo refuse
                (données liées : factures, feuilles de temps...), on
                archive (active=False) à la place plutôt que de planter.
    - Mindomo -> le topic est simplement retiré du diagramme reconstruit.
- Seul le NOM de la tâche est synchronisé dans les deux sens.
  Statut et échéance restent pilotés par Odoo uniquement (affichage seul
  côté Mindomo), car les reconstruire depuis un texte libre serait fragile.
- Chaque tâche est identifiée par un tag [#id] discret en fin de libellé
  Mindomo, ce qui permet de la retrouver et de la renommer de façon fiable
  même si le texte visible change.
- En cas de conflit sur un nom (modifié des deux côtés depuis la dernière
  synchro), le plus récent gagne. Limite technique : Mindomo n'expose
  qu'une date de modification par DIAGRAMME (pas par tâche), donc la
  comparaison se fait à ce niveau de granularité, pas tâche par tâche.

Dépendances : pip install requests
"""

import json
import os
import re
import xmlrpc.client
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

import requests

from config import (
    ODOO_URL,
    ODOO_DB,
    ODOO_USERNAME,
    ODOO_API_KEY,
    MINDOMO_TOKEN,
    MINDOMO_FOLDER_ID,
)

# ---------------------------------------------------------------------------
# CONFIGURATION MINDOMO (base URL fixe, ne dépend pas du compte)
# ---------------------------------------------------------------------------
MINDOMO_BASE_URL = "https://www.mindomo.com/api/v1"

STATE_FILE = "sync_state.json"

# Reconnaît un tag [#123] en fin de libellé pour retrouver l'ID de tâche Odoo
ID_TAG_RE = re.compile(r"\[#(\d+)\]\s*$")


# ---------------------------------------------------------------------------
# ETAT LOCAL (fichier de correspondance projet <-> diagramme)
# ---------------------------------------------------------------------------
def load_state():
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_state(state):
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)


# ---------------------------------------------------------------------------
# ODOO
# ---------------------------------------------------------------------------
def connect_odoo():
    common = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/common")
    uid = common.authenticate(ODOO_DB, ODOO_USERNAME, ODOO_API_KEY, {})
    if not uid:
        raise ConnectionError("Authentification Odoo échouée.")
    models = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/object")
    return uid, models


def get_client_projects(uid, models):
    project_ids = models.execute_kw(
        ODOO_DB, uid, ODOO_API_KEY,
        "project.project", "search",
        [[["active", "=", True], ["partner_id", "!=", False]]]
    )
    return models.execute_kw(
        ODOO_DB, uid, ODOO_API_KEY,
        "project.project", "read",
        [project_ids],
        {"fields": ["id", "name"]}
    )


def get_active_tasks(uid, models, project_id):
    task_ids = models.execute_kw(
        ODOO_DB, uid, ODOO_API_KEY,
        "project.task", "search",
        [[["project_id", "=", project_id], ["active", "=", True]]]
    )
    return models.execute_kw(
        ODOO_DB, uid, ODOO_API_KEY,
        "project.task", "read",
        [task_ids],
        {"fields": ["id", "name", "stage_id", "date_deadline", "write_date"]}
    )


def create_odoo_task(uid, models, project_id, name):
    return models.execute_kw(
        ODOO_DB, uid, ODOO_API_KEY,
        "project.task", "create",
        [{"project_id": project_id, "name": name}]
    )


def rename_odoo_task(uid, models, task_id, name):
    models.execute_kw(
        ODOO_DB, uid, ODOO_API_KEY,
        "project.task", "write",
        [[task_id], {"name": name}]
    )


def delete_odoo_task(uid, models, task_id):
    """
    Tente une suppression définitive de la tâche. Si Odoo refuse (données
    liées : factures, feuilles de temps, etc.), on archive à la place
    plutôt que de faire planter la synchro.
    Retourne True si supprimée, False si seulement archivée.
    """
    try:
        models.execute_kw(
            ODOO_DB, uid, ODOO_API_KEY,
            "project.task", "unlink",
            [[task_id]]
        )
        return True
    except xmlrpc.client.Fault as e:
        print(f"    Suppression impossible ({e.faultString.splitlines()[0]}), archivage à la place.")
        models.execute_kw(
            ODOO_DB, uid, ODOO_API_KEY,
            "project.task", "write",
            [[task_id], {"active": False}]
        )
        return False


# ---------------------------------------------------------------------------
# MINDOMO - appels API
# ---------------------------------------------------------------------------
def mindomo_headers():
    return {"Authorization": f"Bearer {MINDOMO_TOKEN}"}


def get_diagram_metadata(diagram_id):
    """Retourne les métadonnées (dont modificationDate) ou None si absent/supprimé."""
    resp = requests.get(f"{MINDOMO_BASE_URL}/diagrams/{diagram_id}", headers=mindomo_headers())
    if resp.status_code == 200:
        return resp.json()
    return None


def get_diagram_opml(diagram_id):
    """Récupère le contenu actuel du diagramme au format OPML (texte)."""
    resp = requests.get(f"{MINDOMO_BASE_URL}/diagrams/{diagram_id}.opml", headers=mindomo_headers())
    if resp.status_code == 200:
        return resp.text
    return None


def delete_diagram(diagram_id):
    requests.delete(f"{MINDOMO_BASE_URL}/diagrams/{diagram_id}", headers=mindomo_headers())


def import_diagram(opml_path):
    params = {"folderId": MINDOMO_FOLDER_ID} if MINDOMO_FOLDER_ID else {}
    with open(opml_path, "rb") as f:
        files = {"file": (opml_path, f, "application/xml")}
        resp = requests.post(
            f"{MINDOMO_BASE_URL}/diagrams/import",
            headers=mindomo_headers(), params=params, files=files
        )
    if resp.status_code == 200:
        return resp.json()
    print(f"  Erreur import Mindomo ({resp.status_code}) : {resp.text}")
    return None


# ---------------------------------------------------------------------------
# OPML - lecture (parsing) et écriture
# ---------------------------------------------------------------------------
def parse_opml(opml_text):
    """
    Parcourt l'OPML existant et retourne :
      - matched: { task_id(int): label_text_sans_tag }
      - unmatched: [label_text, ...] topics sans tag [#id] -> nouvelles tâches
        potentiellement créées à la main dans Mindomo
    """
    matched, unmatched = {}, []

    root = ET.fromstring(opml_text)
    body = root.find("body")
    if body is None:
        return matched, unmatched

    project_outline = body.find("outline")
    if project_outline is None:
        return matched, unmatched

    for child in project_outline.findall("outline"):
        text = child.get("text", "")
        m = ID_TAG_RE.search(text)
        if m:
            matched[int(m.group(1))] = ID_TAG_RE.sub("", text).strip()
        else:
            unmatched.append(text.strip())

    return matched, unmatched


def extract_name(label_without_tag):
    """Le libellé généré est 'Nom — Statut — Échéance'. On isole le nom (1re partie)."""
    return label_without_tag.split(" | ")[0].strip()


def build_opml(project_name, active_tasks, output_path):
    """
    active_tasks: liste de dict {id, name, stage, deadline}
    """
    opml = ET.Element("opml", version="2.0")
    head = ET.SubElement(opml, "head")
    ET.SubElement(head, "title").text = project_name

    body = ET.SubElement(opml, "body")
    root_outline = ET.SubElement(body, "outline", text=project_name)

    for task in active_tasks:
        details = " | ".join(filter(None, [task.get("stage"), task.get("deadline")]))
        label = f"{task['name']} — {details} [#{task['id']}]" if details else f"{task['name']} [#{task['id']}]"
        ET.SubElement(root_outline, "outline", text=label)

    tree = ET.ElementTree(opml)
    ET.indent(tree, space="  ")
    tree.write(output_path, encoding="utf-8", xml_declaration=True)
    return output_path


def parse_moment(value):
    """
    Normalise une date/heure en timestamp (secondes, float) pour permettre
    la comparaison, que la valeur soit :
      - un entier (epoch en secondes ou en millisecondes)
      - une chaîne ISO 8601 (ex: '2026-07-09T23:36:47.744Z')
    Retourne None si la valeur est vide ou non interprétable.
    """
    if value is None or value == "":
        return None

    if isinstance(value, (int, float)):
        # Si le nombre est trop grand pour être des secondes, on suppose des millisecondes
        return value / 1000.0 if value > 10**12 else float(value)

    if isinstance(value, str):
        try:
            cleaned = value.replace("Z", "+00:00")
            return datetime.fromisoformat(cleaned).timestamp()
        except ValueError:
            try:
                # Format Odoo classique : '2026-07-09 12:34:56'
                return datetime.strptime(value, "%Y-%m-%d %H:%M:%S").replace(
                    tzinfo=timezone.utc
                ).timestamp()
            except ValueError:
                return None

    return None


# ---------------------------------------------------------------------------
# SYNCHRONISATION D'UN PROJET
# ---------------------------------------------------------------------------
def sync_project(uid, models, project, state):
    project_id_str = str(project["id"])
    project_name = project["name"]
    print(f"\n--- Projet : {project_name} ---")

    project_state = state.get(project_id_str, {"diagram_id": None, "tasks": {}})
    prev_tasks_state = project_state.get("tasks", {})

    odoo_tasks = get_active_tasks(uid, models, project["id"])
    odoo_by_id = {t["id"]: t for t in odoo_tasks}

    # --- Lire le diagramme existant (s'il y en a un) ---
    mindomo_matched, mindomo_unmatched = {}, []
    diagram_modification_date = None
    diagram_id = project_state.get("diagram_id")

    if diagram_id:
        metadata = get_diagram_metadata(diagram_id)
        opml_content = get_diagram_opml(diagram_id)
        if metadata and opml_content:
            diagram_modification_date = metadata.get("modificationDate")
            mindomo_matched, mindomo_unmatched = parse_opml(opml_content)
        else:
            print("  Diagramme précédent introuvable (supprimé manuellement ?). Un nouveau sera créé.")
            diagram_id = None

    # Détermine si Mindomo a été modifié depuis la dernière synchro connue
    mindomo_changed_since_sync = False
    last_sync_ts = parse_moment(project_state.get("last_sync"))
    diagram_ts = parse_moment(diagram_modification_date)
    if diagram_ts and last_sync_ts:
        mindomo_changed_since_sync = diagram_ts > last_sync_ts
    elif diagram_ts and not last_sync_ts:
        mindomo_changed_since_sync = True

    # --- 1) Nouvelles tâches créées à la main dans Mindomo (sans tag) ---
    for label in mindomo_unmatched:
        name = label.strip()
        if not name:
            continue
        new_id = create_odoo_task(uid, models, project["id"], name)
        print(f"  + Nouvelle tâche créée dans Odoo depuis Mindomo : « {name} » (id {new_id})")
        odoo_by_id[new_id] = {
            "id": new_id, "name": name, "stage_id": False,
            "date_deadline": False, "write_date": datetime.now(timezone.utc).isoformat(),
        }

    # --- 2) Tâches présentes des deux côtés : détection de renommage / conflit ---
    for task_id, odoo_task in list(odoo_by_id.items()):
        prev = prev_tasks_state.get(str(task_id))
        mindomo_label = mindomo_matched.get(task_id)

        if mindomo_label is None:
            continue  # nouvelle tâche côté Odoo, ou tâche pas encore vue par Mindomo -> sera ajoutée à la reconstruction

        mindomo_name = extract_name(mindomo_label)
        odoo_name = odoo_task["name"]

        if mindomo_name != odoo_name:
            odoo_write_ts = parse_moment(odoo_task.get("write_date"))
            prev_write_ts = parse_moment(prev.get("write_date")) if prev else None
            odoo_changed_since_sync = (
                odoo_write_ts is not None
                and (prev_write_ts is None or odoo_write_ts > prev_write_ts)
            )

            if mindomo_changed_since_sync and not odoo_changed_since_sync:
                # Mindomo a changé depuis la dernière synchro et Odoo non -> Mindomo gagne
                rename_odoo_task(uid, models, task_id, mindomo_name)
                odoo_task["name"] = mindomo_name
                print(f"  ~ Renommage appliqué depuis Mindomo : « {odoo_name} » -> « {mindomo_name} »")
            else:
                # Sinon Odoo gagne par défaut (aucun changement Mindomo détecté, ou Odoo plus récent)
                print(f"  ~ Renommage conservé côté Odoo : « {odoo_name} » (Mindomo proposait « {mindomo_name} »)")

    # --- 3) Détection des suppressions -> suppression réelle des deux côtés ---
    for tid_str, prev_info in prev_tasks_state.items():
        tid = int(tid_str)

        odoo_still_active = tid in odoo_by_id
        mindomo_still_present = tid in mindomo_matched

        if not odoo_still_active and mindomo_still_present:
            # Supprimée/archivée côté Odoo -> on retire aussi le topic Mindomo
            print(f"  - Tâche « {prev_info['name']} » supprimée dans Odoo -> retirée du diagramme Mindomo")
            # (rien à faire ici : elle sera simplement absente de active_tasks_payload
            #  reconstruit à partir de odoo_by_id, donc absente du nouveau diagramme)
        elif odoo_still_active and not mindomo_still_present:
            # Supprimée du diagramme Mindomo -> on supprime aussi côté Odoo
            print(f"  - Tâche « {prev_info['name']} » retirée du diagramme Mindomo -> suppression dans Odoo")
            deleted = delete_odoo_task(uid, models, tid)
            if deleted:
                odoo_by_id.pop(tid, None)
            # si la suppression a échoué et basculé en archivage, la tâche n'est
            # plus "active" côté Odoo -> elle disparaîtra naturellement au prochain passage
            else:
                odoo_by_id.pop(tid, None)

    # --- 4) Reconstruction complète du diagramme ---
    active_tasks_payload = []
    new_tasks_state = {}
    for task_id, task in odoo_by_id.items():
        stage_label = task["stage_id"][1] if task.get("stage_id") else "Non défini"
        deadline = task.get("date_deadline") or ""
        active_tasks_payload.append({
            "id": task_id, "name": task["name"], "stage": stage_label, "deadline": deadline
        })
        new_tasks_state[str(task_id)] = {
            "name": task["name"],
            "write_date": task.get("write_date", ""),
        }

    opml_path = f"project_{project['id']}.opml"
    build_opml(project_name, active_tasks_payload, opml_path)

    if diagram_id:
        delete_diagram(diagram_id)

    new_diagram_id = import_diagram(opml_path)
    if not new_diagram_id:
        print(f"  Échec de la mise à jour du diagramme pour « {project_name} ».")
        return state

    state[project_id_str] = {
        "diagram_id": new_diagram_id,
        "last_sync": datetime.now(timezone.utc).isoformat(),
        "tasks": new_tasks_state,
    }
    print(f"  -> Diagramme synchronisé (id: {new_diagram_id})")
    return state


# ---------------------------------------------------------------------------
# EXECUTION
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    state = load_state()
    uid, models = connect_odoo()
    projects = get_client_projects(uid, models)
    print(f"{len(projects)} projet(s) client trouvé(s) dans Odoo.")

    for project in projects:
        state = sync_project(uid, models, project, state)

    save_state(state)
    print("\nSynchronisation terminée.")
