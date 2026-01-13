import json

shipments = {}

with open("shipments.json", "r") as json_file:
    data = json.load(json_file)

    for value in data:
        shipments[value["id"]] = value


def save():
    with open("shipments.json", "w") as json_file:
        json.dump(
            list(shipments.values()),
            json_file
        )