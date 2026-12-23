"""Optional spreadsheet ingestion and CPU semantic index."""
from collections import Counter
import re

MODEL = "BAAI/bge-small-zh-v1.5"
FIELDS = ("运费", "保修", "单价", "价格", "税率", "有效期", "折扣", "交期", "保质期",
          "重量", "厚度", "吸水率", "防火等级", "起订量", "产地", "付款方式", "发票")
SKU = re.compile(r"(?<![a-z0-9])[a-z]+\d+[a-z0-9]*(?![a-z0-9])", re.I | re.ASCII)


def eligible(question, title, body):
    codes = set(SKU.findall(question.lower()))
    return (codes.issubset(SKU.findall((title + " " + body).lower()))
            and all(field not in question or field in body for field in FIELDS))


def spreadsheet(path):
    from openpyxl import load_workbook
    book = load_workbook(path, read_only=True, data_only=False)
    try:
        for sheet in book:
            rows = sheet.iter_rows(values_only=True)
            names = [str(v).strip() if v is not None else "" for v in next(rows, ())]
            if not names:
                continue
            if not {"型号", "品名"} <= set(names) or len(set(names)) != len(names) or "" in names:
                raise ValueError(f"{sheet.title} 需要唯一非空表头，含型号和品名")
            for n, row in enumerate(rows, 2):
                record = {k: str(v).strip() for k, v in zip(names, row) if v is not None and str(v).strip()}
                if not record:
                    continue
                source = f"{path.name} / {sheet.title}!{n}"
                if any(v.startswith("=") for v in record.values()):
                    raise ValueError(f"{source} 请先将公式转换为值")
                if not record.get("型号") or not record.get("品名"):
                    raise ValueError(f"{source} 缺少型号或品名")
                title = record["型号"] + " " + record["品名"]
                yield source, title, "；".join(f"{k}：{v}" for k, v in record.items()) + "。"
    finally:
        book.close()


def fuse(*lists):
    total = Counter()
    for ranking in lists:
        for rank, idx in enumerate(ranking, 1):
            total[idx] += 1 / (10 + rank)
    return [i for i, _ in total.most_common()]


class Dense:
    def __init__(self, docs, model=MODEL):
        import faiss
        from sentence_transformers import SentenceTransformer
        self.encoder = SentenceTransformer(model, device="cpu")
        vectors = self.encode([t + "。" + b for _, t, b in docs])
        self.index = faiss.IndexFlatIP(vectors.shape[1])
        self.index.add(vectors)

    def encode(self, texts):
        return self.encoder.encode(texts, normalize_embeddings=True,
                                   show_progress_bar=False, convert_to_numpy=True).astype("float32")

    def rank(self, questions, cutoff):
        vectors = self.encode(["为这个句子生成表示以用于检索相关文章：" + q for q in questions])
        scores, indices = self.index.search(vectors, self.index.ntotal)
        return [[int(i) for i, s in zip(ids, values) if s >= cutoff]
                for ids, values in zip(indices, scores)]
