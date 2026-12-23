# Rank Trace

[运行演示](#本地运行) · [排序实现](ranktrace/search.py) · [评估指标](ranktrace/metrics.py) · [标注数据](data/queries.json) · [![Tests](https://github.com/325146/rank-trace-lab/actions/workflows/test.yml/badge.svg)](https://github.com/325146/rank-trace-lab/actions/workflows/test.yml)

**一个能解释每次命中的中英文检索实验。** 同一句话跑两路 BM25，逐条查看匹配片段、原始名次和融合得分。只用 Python 标准库，断网也能重建索引并复算报告。



[English quick start](README.en.md) · [参与贡献](CONTRIBUTING.md) · [MIT](LICENSE)

## 从一个排序错误开始

搜索[「写操作被锁住了」](#本地运行)，排在第一的是 *GitHub Actions 依赖缓存*。这篇文章里的「操作系统」和「锁文件」让两路检索同时给出高分。真正相关的 *Database is locked* 排在第二。

换成「服务限流后隔多久才能再发」，单字检索把 *HTTP 429 与退避重试* 排在第三。另一条路径匹配到完整的「限流」，把它排在第一。融合后的得分为 `1/13 + 1/11 ≈ 0.16783`，最终升至第一。

## 本地运行

在仓库根目录使用 Python 3.10 或更高版本。交互页读取预先计算的 [demo.json](demo.json)，命令行支持任意查询。

```sh
python3 -m ranktrace search "写操作被锁住了"
python3 -m ranktrace search "服务限流后隔多久才能再发" --json -k 1
python3 -m ranktrace evaluate
python3 -m unittest discover -s tests -v
```

在项目根目录执行 `python -m http.server 8000 --bind 127.0.0.1`，打开 [本地演示](http://127.0.0.1:8000/#q12)。Windows 可将上面的 python3 换成 python。网页读取静态报告，不向外部服务发送查询。

## 实测结果

样例包含 [16 篇中英混排短文](data/docs.json) 和 15 条手工标注查询。下表是默认参数下逐条计算后取的算术平均值。

| 方法 | MRR@5 | nDCG@5 | Recall@5 |
| :--- | ---: | ---: | ---: |
| 标识符与汉字 · BM25 | 0.8222 | 0.8417 | 0.9000 |
| 字符片段 · BM25 | 0.8467 | 0.8652 | 0.9333 |
| 两路融合 · RRF | **0.9333** | **0.9501** | **1.0000** |

前五条覆盖了全部已标注的相关文档，但有两条查询的首位结果仍然错误。样例用于复现不同的命中和失败方式，规模小、标注主观，无法据此判断线上收益。

## 实现与取舍

- **分词**　先做 Unicode NFKC 归一化。`word` 路径保留英文标识符，也拆开驼峰，中文逐字索引。`char` 路径对连续汉字取二元片段，对英文和数字取三元片段，较短的串整体保留。
- **检索**　标题和正文合并，分别建立倒排索引。BM25 采用 `k₁ = 1.2`、`b = 0.75`。查询词去重，未匹配的文档不参与该路排序。
- **融合**　对每条命中累加 `1 / (10 + rank)`。名次从 1 开始，缺席贡献为零。同分按文档 ID 升序排列。先融合完整结果，再截取前 k 条。
- **评估**　相关性分为 2（直接回答）、1（部分相关）、0（无关或未标注）。MRR 看首个相关结果的倒数名次，Recall 看相关文档覆盖率，nDCG 用 `(2^grade − 1) / log₂(rank + 1)` 计算增益，再按理想排序归一化。

两条路径都依赖字面重合。面对同义改写，或者两路同时误判时，单靠名次融合很难纠正结果。短文本之外的用途还需检验分词策略、标注覆盖和内存占用。

## 换一组数据

按 [文档](data/docs.json) 和 [查询](data/queries.json) 的 JSON 数组格式准备文件。文档 ID 应唯一，每条查询至少包含一篇正相关文档。未知 ID、重复 ID 和无效分值都会报错。

```sh
python3 -m ranktrace evaluate --docs data/docs.json --queries data/queries.json -k 3 --rrf-k 20
python3 -m ranktrace export -o demo.json
```

`-k` 控制展示或评估的截断位置，`--rrf-k` 控制名次平滑常数。导出报告保留每路的匹配片段和名次，漏检的标注文档显示为 `rank: null`。测试会逐字比对默认导出与仓库内的报告，防止展示数据与代码脱节。

**数据注意事项**　导出的 JSON 包含文档全文和查询。使用自己的数据时，将报告保存在仓库外，不要上传敏感内容。要单独查看，可把 index.html、app.js、lab.css、mark.svg 复制到空目录，把报告命名为 demo.json 后放进去，在该目录启动本地服务。

维护联系见 [贡献指南](CONTRIBUTING.md)。
