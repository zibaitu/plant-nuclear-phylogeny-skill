"""Regression tests using only the five fictional Demo tips. No real study data."""
import csv
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"


class ProjectTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        for name in ("species.tsv", "tree.nwk", "events.tsv"):
            shutil.copyfile(ROOT / "examples" / "Demo" / name, self.folder / name)
        ids = ["A1", "A2", "B1", "B2", "B3"]
        self.table("papers", "id source status notes", [["P", "simulation", "reviewed", "test only"]])
        self.table("reading", "paper source methods results limitations figures supplement decision",
                   [["P", "simulation", "test", "test", "test", "F", "none", "done"]])
        self.table("figures", "paper figure location basis action reason newick",
                   [["P", "F", "test", "nuclear", "tree", "simulation", (self.folder / "tree.nwk").read_text().strip()]])
        self.table("coverage", "id status refs search", [[i, "direct", "P", "test"] for i in ids])
        keys = "order family genus synonyms citations cited_by".split() + ids
        self.table("searches", "key round database date query result", [[k, 1, "test", "test", k, "simulation"] for k in keys])
        self.nodes = ["A1,A2,B1,B2,B3", "A1,A2", "B1,B2,B3", "B2,B3", "E01"]

    def table(self, name, header, data):
        with (self.folder / (name + ".tsv")).open("w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f, delimiter="\t", lineterminator="\n")
            writer.writerow(header.split())
            writer.writerows(data)

    def evidence(self, keys):
        self.table("evidence", "key refs figure decision", [[k, "P", "F", "simulation"] for k in keys])

    def run_step(self, expected, *options):
        result = subprocess.run([sys.executable, "-X", "utf8", SCRIPTS / "project.py", self.folder,
                                 "TestOrder", *options], capture_output=True)
        state = json.loads((self.folder / "project_state.json").read_text(encoding="utf-8"))
        self.assertEqual(state["status"], expected, result.stdout + result.stderr)
        self.assertEqual(result.returncode, 2 if expected == "work" else 0, result.stderr)
        return state

    def test_resume_and_reject_stale_plot(self):
        self.evidence(self.nodes)
        self.run_step("rendered", "--through", "7")
        self.run_step("review")
        (self.folder / "review.md").write_text("Simulation only", encoding="utf-8")
        self.run_step("complete", "--finish")
        self.evidence(self.nodes[1:])
        work = self.run_step("work")
        self.assertEqual(work["next_task"]["key"], self.nodes[0])
        self.assertEqual(work["next_stage"], 6)
        self.assertFalse(work["outputs"])
        check = subprocess.run([sys.executable, SCRIPTS / "check.py", self.folder, "TestOrder", "project"],
                               capture_output=True)
        self.assertNotEqual(check.returncode, 0)
        self.evidence(self.nodes)
        self.run_step("review")

    def test_event_choice_and_repair(self):
        self.evidence(self.nodes[:-1])
        self.assertTrue(self.run_step("work")["choice_required"])
        self.assertFalse(self.run_step("work", "--audit-mode", "joint")["outputs"])
        split = self.run_step("review", "--audit-mode", "split")
        self.assertIn("TestOrder_CONFIRMED_EVENTS_project.pdf", split["outputs"])
        self.evidence(self.nodes)
        self.assertIn("TestOrder_project.pdf", self.run_step("review")["outputs"])


if __name__ == "__main__":
    unittest.main()
