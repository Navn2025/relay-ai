from working_memory import WorkingMemory


def map_requirements(memory: WorkingMemory):

    requirements = []

    for key, value in memory.model_dump().items():

        if key == "project":
            continue

        if value is None or value == []:
            continue

        values = value if isinstance(value, list) else [value]

        if key == "unresolved_requirements":
            status = "unresolved"

        elif key == "preferences":
            status = "preference"

        else:
            status = "confirmed"

        requirements.append({
            "key": key,
            "values": values,
            "status": status
        })

    return requirements