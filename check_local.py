"""Run with a local OpenAI-compatible server on port 11434."""
import sys
from pathlib import Path
from qa import Index, answer

checks = [
    ('T600 每箱几片？','4 片'),
    ('M800 墙砖每箱几片？','6 片'),
    ('运输途中破损的货物放哪里？','隔离区'),
    ('客户退货需要提供什么？','原销售单号'),
    ('库存预警时谁核对在途数量？','采购员'),
    ('出库漏单由谁确认？','主管'),
    ('T900 每箱几片？','资料不足'),
    ('退货运费是多少？','资料不足'),
]


def run(model):
    index = Index(Path(__file__).parent/'docs')
    failed = []
    for question, expected in checks:
        reply = answer(index, question, model)
        if '本地模型不可用' in reply:
            raise RuntimeError('请检查本地推理服务')
        print(question, reply, sep='\n')
        if expected not in reply.split('来源：')[0]:
            failed.append((question,expected))
        print()
    if failed:
        raise AssertionError(failed)


if __name__ == '__main__':
    run(sys.argv[1])
