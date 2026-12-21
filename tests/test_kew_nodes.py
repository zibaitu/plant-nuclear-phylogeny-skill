"""Check full-tree node identities, missing values and projected subtrees."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from kew_browser import base_tree, node_evidence


class KewNodes(unittest.TestCase):
    def test_complete_tree(self):
        data = node_evidence(base_tree())
        nodes = data["nodes"]
        self.assertEqual(len(nodes), 20374)
        self.assertEqual(len(set(data["datedTips"])), 7215)
        self.assertEqual(sum(row[1] is not None for row in nodes.values()), 20373)
        self.assertEqual(sum(len(row) == 5 for row in nodes.values()), 4718)
        for index, row in nodes.items():
            self.assertEqual(index, row[0])
            self.assertTrue(row[1] is None or 0 <= row[1] <= 1)
            self.assertIn(len(row), (2, 5))
            if len(row) == 5:
                self.assertTrue(0 < row[2] <= 154 and 0 < row[3] <= 247 and 2 <= row[4] <= 7215)
        self.assertIsNone(nodes[24736][1])
        self.assertEqual(nodes[20376], [20376, 1, 153.41, 245.69, 7214])

    def test_projected_tree(self):
        names = ["Amborella trichopoda", "Brasenia schreberi", "Kadsura heteroclita"]
        tree = dict(names=names, parent=[3, 3, 4, 4], child=[0, 4, 1, 2])
        data = node_evidence(tree)
        self.assertEqual(data["nodes"][4], [20376, 1, 153.41, 245.69, 7214])
        self.assertTrue({1, 2}.issubset(data["datedTips"]))
        tree.update(parent=[3, 4, 4, 3], child=[4, 0, 1, 2])
        with self.assertRaises(ValueError):
            node_evidence(tree)


if __name__ == "__main__":
    unittest.main()
