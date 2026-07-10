import xml.etree.ElementTree as ET


def stage_name(task):

    stage = task.get("stage_id")

    if isinstance(stage, list) and len(stage) > 1:
        return stage[1]

    return ""


def build_opml(
    project_name,
    tasks,
    output_file
):

    opml = ET.Element(
        "opml",
        version="2.0"
    )

    head = ET.SubElement(opml, "head")

    ET.SubElement(
        head,
        "title"
    ).text = project_name

    body = ET.SubElement(
        opml,
        "body"
    )

    root = ET.SubElement(
        body,
        "outline",
        text=project_name
    )

    for task in tasks:

        deadline = task.get(
            "date_deadline"
        ) or ""

        status = stage_name(task)

        label = (
            f"{task['name']} | "
            f"{status} | "
            f"{deadline} "
            f"[#{task['id']}]"
        )

        ET.SubElement(
            root,
            "outline",
            text=label
        )

    tree = ET.ElementTree(opml)

    tree.write(
        output_file,
        encoding="utf-8",
        xml_declaration=True
    )