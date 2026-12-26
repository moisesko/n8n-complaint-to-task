"""Checks workflow.json without running n8n: connections, secrets and where failures end up."""
import json
import unittest
from pathlib import Path

FLOW = json.loads(Path(__file__).with_name("workflow.json").read_text())
NODES = {node["name"]: node for node in FLOW["nodes"]}
TEAMS = ["maintenance", "housekeeping", "reception"]


def outputs(name):
    """One list of next nodes for each output of this node."""
    return [[link["node"] for link in output] for output in FLOW["connections"].get(name, {}).get("main", [])]


def paths(name, seen=()):
    """Every route from this node to a node with nothing after it."""
    seen = seen + (name,)
    following = [node for output in outputs(name) for node in output if node not in seen]
    if not following:
        return [seen]
    return [path for node in following for path in paths(node, seen)]


def number_of_outputs(node):
    kind = node["type"].split(".")[-1]
    if kind == "if":
        return 2
    if kind == "switch":
        return len(node["parameters"]["rules"]["values"]) + 1
    return 2 if node.get("onError") == "continueErrorOutput" else 1


class Workflow(unittest.TestCase):
    def test_connections_point_to_real_nodes_and_every_node_is_reached(self):
        reached = {name for path in paths("Receive complaint") for name in path}
        linked = {name for source in FLOW["connections"] for output in outputs(source) for name in output}
        self.assertEqual(reached, set(NODES))
        self.assertLessEqual(linked | set(FLOW["connections"]), set(NODES))

    def test_no_output_is_left_open(self):
        for name, node in NODES.items():
            if node["type"].endswith("respondToWebhook"):
                continue
            connected = outputs(name)
            self.assertEqual(len(connected), number_of_outputs(node), name)
            self.assertTrue(all(connected), name)

    def test_every_failure_ends_with_a_person(self):
        failures = []
        for name, node in NODES.items():
            kind = node["type"].split(".")[-1]
            if kind == "if":
                failures += outputs(name)[1]  # the "false" output
            if kind == "switch" or node.get("onError") == "continueErrorOutput":
                failures += outputs(name)[-1]  # the fallback or error output
        self.assertGreaterEqual(len(failures), 7)
        for start in failures:
            for path in paths(start):
                self.assertIn("Alert a person", path, path)
                self.assertEqual(path[-1], "Reply needs a person", path)

    def test_a_failed_alert_is_not_hidden(self):
        self.assertNotIn("onError", NODES["Alert a person"])

    def test_no_credentials_inside(self):
        def keys_and_values(item):
            if isinstance(item, dict):
                for key, value in item.items():
                    yield key.lower()
                    yield from keys_and_values(value)
            elif isinstance(item, list):
                for value in item:
                    yield from keys_and_values(value)
            elif isinstance(item, str):
                yield item.lower()

        for text in keys_and_values(FLOW):
            for word in ("credential", "password", "apikey", "api_key", "authorization", "bearer ", "secret"):
                self.assertNotIn(word, text)

    def test_only_the_local_model_and_a_placeholder_address(self):
        urls = [node["parameters"]["url"] for node in NODES.values() if "url" in node["parameters"]]
        self.assertEqual(urls, ["http://localhost:11434/api/chat",
                                "https://example.com/replace-with-your-alert-address"])

    def test_each_team_has_its_own_branch_and_table(self):
        rules = NODES["Switch by team"]["parameters"]["rules"]["values"]
        self.assertEqual([rule["outputKey"] for rule in rules], TEAMS)
        for team, output in zip(TEAMS, outputs("Switch by team")):
            self.assertEqual(output, [f"Save {team} task"])
            self.assertEqual(NODES[output[0]]["parameters"]["dataTableId"]["value"], f"tasks_{team}")


if __name__ == "__main__":
    unittest.main()
