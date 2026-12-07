from pathlib import Path
from qa import Index, answer

cases = [
    ('T600 每箱几片？','T600 防滑砖'),
    ('M800 墙砖尺寸是多少？','M800 墙砖'),
    ('T600 收货需要核对什么？','T600 防滑砖'),
    ('同一房间配货要注意哪个色号？','M800 墙砖'),
    ('采购入库怎么验收？','采购收货'),
    ('采购收货要登记哪些信息？','采购收货'),
    ('到货破损放哪里？','到货破损'),
    ('运输途中破损谁来确认补发？','到货破损'),
    ('销售发货需要谁签字？','销售发货'),
    ('仓管员拣货后核对哪些资料？','销售发货'),
    ('盘点表和库存不一致怎么办？','盘点差异'),
    ('盘点后发生的出入库算哪一期？','盘点差异'),
    ('发现出库漏单如何补录？','漏单补录'),
    ('重复单号可以再次入账吗？','漏单补录'),
    ('客户退货需要什么资料？','销售退货'),
    ('已拆箱的商品由谁判定？','销售退货'),
    ('安全库存过低怎么补货？','库存预警'),
    ('补货前谁核对在途数量？','库存预警'),
    ('T900 每箱几片？',None), ('员工年假怎么算？',None),
    ('明天天气怎么样？',None), ('运费如何报销？',None),
    ('T600 的保修期是多久？',None), ('客户退货运费是多少？',None),
]


def run():
    index = Index(Path(__file__).parent/'docs')
    top1 = top2 = rejected = 0
    for question, target in cases:
        titles = [doc[1] for doc in index.search(question)]
        if target:
            top1 += titles[:1] == [target]
            top2 += target in titles
        else:
            rejected += not titles
        print(question, target, '=>', titles)
    count = sum(bool(target) for _,target in cases)
    print(f'Top-1 {top1}/{count} | Top-2 {top2}/{count} | 拒答 {rejected}/{len(cases)-count}')
    assert '来源：业务手册.md / T600 防滑砖' in answer(index,'T600 每箱几片？')
    assert answer(index,'T900 每箱几片？').startswith('资料不足')


if __name__ == '__main__':
    run()
