from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from scripts import architecture_diagrams as diagrams


class ArchitectureDiagramsTests(unittest.TestCase):
    def test_python_package_imports_are_local_edges(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "pkg").mkdir()
            (root / "pkg" / "__init__.py").write_text("", encoding="utf-8")
            (root / "pkg" / "a.py").write_text("from pkg.b import work\n", encoding="utf-8")
            (root / "pkg" / "b.py").write_text("def work(): pass\n", encoding="utf-8")
            index = diagrams.generate(root, root / "graphs", render=False)
        self.assertIn(("pkg/a.py", "pkg/b.py"), {tuple(edge) for edge in index["edges"]})

    def test_python_sibling_script_imports_are_local_edges(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "scripts").mkdir()
            (root / "scripts" / "a.py").write_text("import b\n", encoding="utf-8")
            (root / "scripts" / "b.py").write_text("VALUE = 1\n", encoding="utf-8")
            index = diagrams.generate(root, root / "graphs", render=False)
        self.assertIn(("scripts/a.py", "scripts/b.py"), {tuple(edge) for edge in index["edges"]})

    def test_unresolved_external_import_is_ignored(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "a.py").write_text("import requests\n", encoding="utf-8")
            index = diagrams.generate(root, root / "graphs", render=False)
        self.assertEqual([], index["edges"])


if __name__ == "__main__":
    unittest.main()
