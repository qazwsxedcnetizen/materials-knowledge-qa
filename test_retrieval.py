import tempfile
import unittest
from pathlib import Path

from qa import Index, answer
from retrieval import eligible, fuse, spreadsheet

ROOT = Path(__file__).parent


class RetrievalTests(unittest.TestCase):
    def test_rrf_and_sku(self):
        self.assertEqual(fuse([1, 3], [2, 3]), [3, 1, 2])
        self.assertFalse(eligible("MHE1 重量", "MHE11", "重量 10kg"))
        self.assertFalse(eligible("MHE1 与 MM54", "MHE1", "每箱两块"))
        self.assertFalse(eligible("t600 保修期", "T600", "防滑砖"))

    def test_semantic_filter_before_fusion(self):
        idx = Index(ROOT / "docs")
        self.assertEqual(idx.ranking("T900 的尺寸", "hybrid", [1, 0]), [])
        self.assertEqual(idx.ranking("", "dense", [1]), [])
        self.assertEqual(idx.ranking("地面砖", "hybrid", [0]), [0])

    def test_excel(self):
        idx = Index(ROOT / "docs", mode="bm25", xlsx=ROOT / "specs.xlsx")
        result = answer(idx, "mld5 每箱重量")
        self.assertIn("33.41 kg", result)
        self.assertIn("Gris Fleury20!3", result)
        self.assertEqual(idx.search("MM55 厚度"), [])

    def test_bad_sheet(self):
        from openpyxl import Workbook
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "broken.xlsx"
            book = Workbook()
            book.active.append(["型号", "品名", "每箱片数"])
            book.active.append(["T1", "样例", "=2+2"])
            book.save(path)
            with self.assertRaisesRegex(ValueError, "公式"):
                list(spreadsheet(path))


if __name__ == "__main__":
    unittest.main()
