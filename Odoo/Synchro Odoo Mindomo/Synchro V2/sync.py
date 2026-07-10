import os
from datetime import datetime

from odoo_client import OdooClient
from mindomo_client import MindomoClient

from opml_builder import build_opml

from state_manager import (
    load_state,
    save_state
)


TEMP_DIR = "tmp"

os.makedirs(
    TEMP_DIR,
    exist_ok=True
)


def sync_project(
    odoo,
    mindomo,
    project,
    state
):

    project_id = str(project["id"])

    project_name = project["name"]

    print(
        f"\nProjet : {project_name}"
    )

    project_state = (
        state["projects"]
        .get(project_id)
    )

    tasks = odoo.get_tasks(
        project["id"]
    )
    print(f"{len(tasks)} tâche(s) trouvée(s)")
    opml_file = (
        f"{TEMP_DIR}/"
        f"{project_id}.opml"
    )

    build_opml(
        project_name,
        tasks,
        opml_file
    )

    if project_state:

        print(f"Projet {project_name} déjà synchronisé")
        return

    # if project_state:

    #     old_diagram = (
    #         project_state
    #         ["diagram_id"]
    #     )

    #     try:

    #         mindomo.delete_diagram(
    #             old_diagram
    #         )

    #         print(
    #             "Ancien diagramme supprimé"
    #         )

    #     except Exception as e:

    #         print(
    #             f"Suppression ignorée: {e}"
    #         )

    diagram_id = mindomo.import_opml(
        opml_file
    )

    print(f"Diagramme créé : {diagram_id}")

    state["projects"][
        project_id
    ] = {

        "diagram_id": (
            diagram_id
        ),

        "project_name":
            project_name,

        "last_sync":
            datetime.utcnow()
            .isoformat()
    }

    print(
        "Diagramme Mindomo créé"
    )


def main():

    odoo = OdooClient()

    mindomo = MindomoClient()

    state = load_state()

    projects = odoo.get_projects()

    print(
        f"{len(projects)} projets trouvés"
    )

    for project in projects:

        try:

            sync_project(
                odoo,
                mindomo,
                project,
                state
            )

        except Exception as e:

            print(
                f"Erreur projet "
                f"{project['name']} : "
                f"{e}"
            )

    save_state(state)

    print(
        "\nSynchronisation terminée"
    )


if __name__ == "__main__":
    main()