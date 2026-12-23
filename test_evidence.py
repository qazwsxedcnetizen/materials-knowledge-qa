import json
import unittest
from pathlib import Path

from cases import CASES
from qa import Index
from retrieval import eligible

ROOT = Path(__file__).parent


class EvidenceTest(unittest.TestCase):
    def test_property_requires_support_not_just_topic(self):
        # Positive controls: a newly added policy must be discoverable.
        tests = [
            ("信用卡退款几个工作日到账", "客户可退货", "退款在3个工作日内到账"),
            ("采购申请需要几级审批", "采购员提交申请", "采购申请实行两级审批"),
            ("通知由谁发短信", "由仓库发邮件", "由仓库发短信"),
            ("能否寄到海外", "销售发货需复核", "支持跨境配送"),
            ("库管工资", "仓库验收", "库管月薪见附件"),
            ("MM53 每箱有多重", "每箱2片", "每箱重量33.41 kg"),
            ("少发货如何赔付", "少发货需要补发", "少发货可申请赔偿"),
        ]
        for q, absent, present in tests:
            with self.subTest(q=q):
                self.assertFalse(eligible(q, "MM53", absent))
                self.assertTrue(eligible(q, "MM53", present))

    def test_sku_and_conjunctive_attributes(self):
        self.assertTrue(eligible("ｍｍ５３ 重量", "MM53", "重量5kg"))
        self.assertFalse(eligible("MM53 重量及厚度", "MM53", "重量5kg"))
        self.assertFalse(eligible("MM53 重量", "MM530", "重量5kg"))
        self.assertTrue(eligible("MM53 重量及厚度", "MM53", "重量5kg，厚度2cm"))

    def test_product_code_is_not_an_answer(self):
        body = "型号：Y304；品名：石材；每箱片数：6；光泽度：45。"
        self.assertTrue(eligible("Y304 的光泽度", "石材", body))
        self.assertTrue(eligible("查询 Y304", "石材", body))
        self.assertFalse(eligible("Y304 的透光系数", "石材", body))
        self.assertFalse(eligible("Y304 每箱几片，面积多少", "石材", body))
        self.assertFalse(eligible("Y304 每箱几片，能打几折", "石材", body))
        self.assertTrue(eligible("Y304 的抗折强度", "石材", body + "抗折强度 40 MPa"))

    def test_disjoint_suites(self):
        questions = [q for q, _ in CASES]
        for filename in ("challenge.json", "validation.json", "holdout.json"):
            rows = json.loads((ROOT / filename).read_text("utf-8-sig"))
            questions.extend(q for q, _ in rows)
        self.assertEqual(len(questions), len(set(questions)))

    def test_both_channels_filter_unsupported_properties(self):
        idx = Index(ROOT / "docs")
        # Inject high-scoring candidates to isolate the evidence gate.
        # Entirely off-topic inputs are covered by the real encoder evaluation.
        for q in ("催退款需要等多久", "销售发货能跨境吗", "采购审批层级", "盘点人员工资", "M800 的含税价格"):
            for mode in ("legacy", "bm25", "dense", "hybrid"):
                with self.subTest(mode=mode, question=q):
                    self.assertEqual(idx.ranking(q, mode, range(len(idx.docs))), [])


if __name__ == "__main__":
    unittest.main()
