# 建材业务知识库问答

一个可离线复现的中文检索项目。模拟手册含 9 个章节，涵盖商品规格、收货、破损、退货、盘点与补货。默认返回命中段落原文、文件名和章节。可选本地模型基于首条证据生成简答。

## 混合检索与 Excel 导入

保留原有标准库模式。增强模式在 CPU 上加载 BGE-small-zh-v1.5，使用 FAISS 的 IndexFlatIP 对归一化向量做精确内积检索。BM25 和向量结果分别过滤型号与属性，再用 RRF 融合。两路同分优先词法顺序。向量模式首次运行需下载模型，离线运行可用 --encoder 指向缓存目录。

~~~bash
python -m pip install -r requirements-retrieval.txt
python qa.py --mode hybrid --xlsx specs.xlsx "MLD5 每箱重量是多少？"
python ablation.py --details ranks.json
python ablation.py --threshold 0.62
python -m unittest
~~~

[示例工作簿](specs.xlsx) 将 [Marazzi 2024 年 6 月目录](https://srv-lamp.marazzigroup.com/catalogo/upload/prodotti/documentibrand/Marazzi_Listino_Prezzi_Giugno_2024.pdf#page=52) 中 Gris Fleury20 的 5 条包装规格整理为中文列，可用 specs.py 重建。它是从公开资料转录的示例，不是厂家原始工作簿。可导入其他 .xlsx，各工作表首行须含唯一的“型号”“品名”等列名，公式需先转成值。每行一条证据，返回文件、工作表和行号。MLD5 应命中 Gris Fleury20 第 3 行，每箱 33.41 kg。

## 100 题检索对比

语料共 9 节业务手册和 5 行规格。原 24 题加 76 道合成回归题，80 道有唯一目标、20 道应拒答。每题只标注一个目标章节或规格行。Recall@1 与全排名 MRR 均在 80 题上计算，未命中计零。拒答率在 20 道无答案题上计算。所有组共享型号和属性过滤，BM25 使用词项重合门槛。向量阈值在这组题上比较后选择，结果仅供开发回归，不能当作独立测试集或生成答案准确率。

| 检索方式 | Recall@1 | MRR | 正确拒答 | 有答案却拒答 |
| --- | ---: | ---: | ---: | ---: |
| BM25 | 59/80 | 0.7438 | 15/20 | 20/80 |
| BGE，0.50 | 73/80 | 0.9292 | 14/20 | 3/80 |
| BM25 + BGE + RRF，0.50 | 75/80 | 0.9417 | 14/20 | 3/80 |
| BGE，0.62 | 36/80 | 0.4500 | 19/20 | 42/80 |
| BM25 + BGE + RRF，0.62 | 64/80 | 0.8000 | 15/20 | 15/80 |

默认增强阈值 0.50 侧重召回。混合检索比 BM25 多找对 16 题，也多误接了 1 道无答案题。例如“客户退货几天退款到账”仍命中只讲退货手续的章节。提高向量阈值无法拦截所有词法误召回。含时限和费用的回答应核对原文。

复现环境为 Windows、Python 3.13、sentence-transformers 6.3.0、faiss-cpu 1.13.2、openpyxl 3.1.5。

## 运行

使用 Python 3.10 以上版本，默认模式只依赖标准库。

~~~bash
python qa.py "T600 每箱几片？"
python qa.py "盘点表和库存不一致怎么办？"
python qa.py "T900 每箱几片？"
python evaluate.py
python test_qa.py
~~~

运行 python qa.py 可连续提问。将 UTF-8 Markdown 放到 docs 目录，按二级标题划分章节。也可通过 --docs 指定语料目录。修改后重新运行即可重建索引。

## 检索与来源

1. 保留 SKU 型号，中文按相邻双字切分。标题参与两次计数。
2. 分别计算 BM25 和稀疏 TF-IDF 余弦相似度，使用倒数排名融合选出最多两个候选。
3. 商品型号不匹配时排除该段。对运费、价格、保修等指定属性检查原文是否覆盖。没有候选则提示资料不足。
4. 默认显示首条原文。若本机已有兼容 chat completions 的服务，可加 --model 和模型名，接口为 127.0.0.1:11434/v1/chat/completions。模型调用失败回退到原文。来源由程序附加。

## 小样本回归

evaluate.py 含 18 道已知章节题和 6 道无答案题。初版 Top-1 命中 18/18，拒答 4/6，保修期和退货运费问题仅凭商品或流程词就命中了段落。加入属性检查后，同一题集 Top-1 命中 18/18，拒答 6/6。

这些题用于开发和回归，结果只衡量章节匹配和拒答。词面相似但含义不同的问题仍可能误召回。

## 本地模型实测

实测环境为 Windows CPU、llama.cpp b13045 和 Qwen2.5-0.5B-Instruct Q4_K_M。使用官方 GGUF 文件与 llama-server，在独立终端运行下列命令，按实际路径替换模型文件名。

~~~bash
llama-server -m qwen2.5-0.5b-instruct-q4_k_m.gguf --host 127.0.0.1 --port 11434 -c 2048 -t 4 --alias qwen-lab
~~~

另开终端运行 python check_local.py qwen-lab。脚本检查最终回复中的预期关键词。六道有证据问题会调用模型，另两道在检索阶段拒答。模型需返回可在原段落定位的连续摘录，未通过则展示整段证据。该检查只验证出处，无法保证摘录完整或切题。

| 实测输入 | 处理路径 |
| --- | --- |
| T600、M800 每箱片数 | 两次摘录未通过原文核对，展示原文及来源 |
| 破损隔离、退货凭证、在途数量、漏单确认 | 四次返回可定位的摘录及来源 |
| T900 每箱片数、退货运费 | 两次拒答 |

停止本地服务后再运行 python qa.py "T600 每箱几片？" --model qwen-lab，实测返回原段落与来源。python test_qa.py 可离线检查接口请求、错误数字拦截、服务超时和拒答。小样本实测用于复现路径，实际输出可能因模型或运行环境变化。
