"""Domain vocabulary for evidence checks, independent of QA examples and labels."""
import re
import unicodedata

# Each group denotes one requested property. Merely mentioning the product or
# workflow is insufficient. Adding a source with the property makes it eligible.
PROPERTIES = (
    ("运费", "配送费", "物流费", "快递费", "邮费"),
    ("保修", "质保", "保固"),
    ("单价", "价格", "售价", "报价", "多少钱", "价钱"),
    ("税率", "税点"), ("有效期",), ("优惠", "打折", "折扣", "打几折", "几折"),
    ("交期", "交货期"), ("保质期",), ("重量", "多重", "箱重", "净重", "毛重", "公斤", "千克", "kg"),
    ("厚度", "多厚", "砖厚"),
    ("抗折强度", "抗弯强度", "断裂模数"), ("耐磨", "磨耗"), ("莫氏硬度", "硬度"),
    ("抗冻", "耐冻", "冻融"), ("防污", "耐污染"), ("环保等级", "环保级别"),
    ("检测报告", "检验报告", "质检报告"), ("合格证", "合格证明"), ("下载", "下载地址"), ("吸水率",), ("防火等级", "耐火等级"),
    ("起订量", "起购量"), ("产地", "哪里生产"), ("付款方式", "支付方式", "结算方式"),
    ("支付宝",), ("发票", "开票"), ("防滑系数", "摩擦系数"),
    ("退款", "退钱", "返款", "退回款", "退回货款", "到账"),
    ("赔偿", "赔付", "理赔", "赔款"), ("罚款", "处罚", "扣款", "扣钱"),
    ("月薪", "工资", "薪酬", "薪资", "年薪"), ("奖金", "绩效奖"),
    ("短信", "短消息"), ("微信", "微信群"), ("邮件", "电子邮箱", "邮箱"),
    ("网址", "链接", "网站", "域名"), ("电话", "热线", "手机号"),
    ("国外", "境外", "海外", "跨境", "国际快递"),
    ("营业时间", "工作时间", "下班", "上班", "营业时段"),
)

# Questions about timing / levels need an actual time or count in the evidence.
QUANTIFIED = (
    (r"多久|多长时间|[几多少]+个?(?:工作日|小时|分钟|天|周|个月)|时限|期限",
     r"(?:[一二三四五六七八九十百半两\d]+个?(?:工作日|小时|分钟|天|周|个月)|当日|当天|即时|实时|不限时)"),
    (r"(?:几|多少)(?:个)?(?:级|层|道).*审|审批.*(?:层级|几级|多少级|几道)",
     r"(?:[一二三四五六七八九十两\d]+(?:级|层|道)|无需审批|免审)"),
    (r"百分之几|多少比例|什么比例", r"\d+\s*%|百分之|全额"),
)


def normalize(value):
    return unicodedata.normalize("NFKC", value).casefold()


def supports(question, passage):
    q, p = normalize(question), normalize(passage)
    for terms in PROPERTIES:
        if any(t in q for t in terms) and not any(t in p for t in terms):
            return False
    if re.search(r"钱.*退回|退回.*钱", q) and not re.search(r"退款|退回.*钱|退回.*款", p):
        return False
    return all(not re.search(ask, q) or re.search(proof, p) for ask, proof in QUANTIFIED)


# Expand both retrieval queries. Evidence checks still see only the original request.
# These are warehouse concepts, not document identifiers.
CONCEPTS = (
    (r"账实|账面.*(?:不符|出入|差)|库存差[额异]|盈亏|盘盈|盘亏", "盘点 库存 不一致 核对 计量单位"),
    (r"验货|验收通过|质检|检验合格", "质检 合格 库位"),
    (r"碎(?:片|砖|掉|裂)|[摔打碰压砸撞]碎|破裂|货损", "破损"),
    (r"在途|路上.*货量|安全线", "在途 数量 补货"),
    (r"漏记|漏登|漏录|忘记登记|没入账", "漏单 补录"),
    (r"拆封|拆过|开过箱", "拆箱"),
)


def expand(question):
    return " ".join([question, *(words for pattern, words in CONCEPTS if re.search(pattern, question))])

# A code is a document constraint, not proof that an arbitrary question can
# be answered. Recognise supported properties or exact custom column names.
PRODUCT_FIELDS = (
    (r"规格|长宽|尺寸|边长|多宽|多长|多大", r"规格|长宽|尺寸|边长|[0-9]\s*[x×*]\s*[0-9]"),
    (r"每箱|一箱|几片|几块|一件|箱规", r"每箱|一箱|每件|箱规"),
    (r"整箱|拆零|散片|包装单位|单片出库", r"整箱|拆零|散片|包装单位"),
    (r"托盘|每托|一托", r"托盘|每托|一托"),
    (r"面积|平米|平方|能铺|覆盖", r"面积|平方米|m2"),
    (r"哪种颜色|什么颜色|配色|色差|混色|色号|同一间|同一房间|配货", r"色号|颜色|色瓷砖|配色|色差"),
    (r"批次|批号|到货|收货|验收|进货", r"收货|验收|批号|批次|到货|进货"),
    (r"发货|出库", r"发货|出库"),
)


def product_supports(question, title, body, sku):
    """Fail closed on an unrecognised SKU-specific request."""
    text = normalize(title + " " + body)
    q = sku.sub("", normalize(question))
    if re.fullmatch(r"[\s?？。!]*(?:(?:请)?(?:介绍|查询|查看|说明)(?:一下)?|是什么|的?(?:基本)?(?:资料|信息|参数|详情|品名|型号))?[\s?？。!]*", q):
        return True
    known = any(term in q for group in PROPERTIES for term in group)
    for intent, proof in PRODUCT_FIELDS:
        if re.search(intent, q):
            if not re.search(proof, text):
                return False
            known = True
    # Preserve user-defined spreadsheet fields without adding a code rule.
    columns = re.findall(r"(?:^|;)([^;:]+):", normalize(body))
    return known or any(field in q for field in columns)
