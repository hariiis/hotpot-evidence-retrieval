# HotpotQA 证据检索

## 1. Introduction

证据检索 (Evidence retrieval) 任务聚焦于从候选文本中找出能够支持回答问题的证据，是信息检索和问答系统中的重要步骤。多跳问答（multi-hop QA）是问答系统中的一类特殊任务，需要结合来自多个段落或文档的信息，并经过多个推理步骤才能得到答案。由于多跳问答任务中的证据更分散、检索路径更长，其 evidence retrieval 也成为了一个更具挑战性的研究问题。在这类任务中，关键证据可能与原始 query 缺乏直接联系，因此仅靠单次 query–passage matching 往往难以找回完整的推理链。

针对多跳问答中后续证据难以直接由原始 query 检索到的问题，已有多项研究提出了检索方法。一类方法会利用已经检索到的证据继续进行下一步检索。例如，Xiong et al. (2021) 提出的多跳 dense retrieval 会递归地检索支持段落，使后续检索能够利用前一跳获得的信息。另一类方法则利用语料库中已有的结构关系。例如，Asai et al. (2020) 将 Wikipedia 段落组织成基于超链接和文档结构构建的图，并在图上逐步检索推理路径 (resoning paths) ，以寻找与原始问题缺乏直接词面联系的后续证据。 

这些研究表明，前一跳信息和文本之间的结构关系都可以为后续证据检索提供线索。本项目借鉴这两点，但采用较为简单的实现方式：从语料库中构建概念共现图 (concept co-occurrence graph)，再利用相邻概念进行 query expansion，以补充原始 query 中缺少的检索线索。 因此，本项目的核心研究问题是：

- 在多跳问答中，概念共现图能否帮助系统更好地找回答案所需的证据？

本项目使用 HotpotQA 研究这一问题。HotpotQA 中的问题需要结合多个 Wikipedia 文档中的信息才能回答，并提供人工标注的 sentence-level supporting facts，因此适合直接评估 evidence retrieval（Yang et al., 2018）。 实验首先建立 BM25、Dense 和 Hybrid 三种 baseline，然后在 BM25 基础上加入基于语料库概念共现图的 query expansion，并比较扩展前后的检索效果。

本项目的假设是：当原 query 与某些关键证据之间的词面重合较低时，concept graph 可以通过引入相关的 bridge concepts 补充检索线索，从而提高证据召回；但由于概念共现并不一定代表真正的语义关系或推理关系，graph expansion 也可能引入噪声并降低检索质量。

## 2. Dataset & Evaluation

### 2.1 Dataset

本项目基于 HotpotQA distractor development set 的前 100 条样本构建句子级证据检索数据集。HotpotQA 原始数据为每个问题提供候选段落和人工标注的 supporting facts；本项目将这些内容进一步转换为统一的 query、passage 和 qrel 三类对象，以便不同检索方法在相同数据和相关性标注下进行比较。

其中，query 对应原始问题，并保留答案和问题类型；passage 对应候选上下文中的非空句子，并使用 title::sentence_index 作为唯一 ID；qrel 则记录某个 query 对应哪些 passages 属于标准答案证据，来源于 HotpotQA 的 supporting_facts。在信息检索中，这三类对象分别对应信息需求、可检索文档和相关性标注。

HotpotQA 的 queries 主要分为 bridge 和 comparison 两类：bridge query 通常需要先通过一条证据识别中间实体，再利用该实体找到后续证据；comparison query 则需要分别获取两个实体的相关信息，再进行比较。本数据集中包含 79 条 bridge queries 和 21 条 comparison queries。

| 项目              | 定义                                 |    数量 |
| ---------------- | --------------------------           | ----:   |
| Query            | 原始问题，并保留答案和问题类型          |   100   |
| Passage          | 上下文中的非空句子                     | 4,085   |
| Qrel             | query 与标准答案 passage 的相关性标注  |   243   |
| Bridge query     | 需要通过中间实体连接证据               |    79   |
| Comparison query | 需要比较两个实体或属性                 |    21   |

与 HotpotQA 原始的逐题候选设置不同，本项目将这 100 个样本中的所有句子合并成一个共享语料库，使每个 query 都需要从同一个包含 4,085 个 passages 的候选集合中找回自己的标准答案证据。这一设置更接近一般的 retrieval task。最终数据包含 100 条 queries 和 243 条正相关 qrels，平均每条 query 对应 2.43 条标准答案证据；所有 qrels 均能对应到有效 passage，num_missing_qrels=0。生成的数据分别保存在 queries.jsonl、passages.jsonl 和 qrels.jsonl 中，并作为后续 baseline 和 graph expansion 实验的统一输入。

### 2.2 Evaluation

本项目主要关注两个问题：关键证据是否被完整找回，以及正确证据是否排在较靠前的位置。因此，实验使用 Recall@5、Recall@10、MRR@10 和 nDCG@10 作为主要评估指标。

1. **Recall@k** 衡量前 k 个检索结果中找回了多少标准答案证据。

$$
\mathrm{Recall@k}
=
\frac{
|\mathrm{Top\text{-}k\ retrieved\ passages} \cap \mathrm{Gold\ passages}|
}{
|\mathrm{Gold\ passages}|
}
$$

由于多跳问答通常需要多条 supporting facts，Recall 能直接反映证据链的完整性。

2. **MRR@k** 关注第一条正确证据出现得有多早。

$$
\mathrm{MRR@k}
=
\frac{1}{|Q|}
\sum_{q \in Q}
\frac{1}{r_q}
$$

其中，$r_q$ 表示 query $q$ 在前 10 个结果中第一条相关 passage 的排名；如果前 10 名中没有相关 passage，则该 query 的得分记为 0。MRR 能反映系统是否能较早找到有效证据，但它不反映其余证据是否也被找回。

3. **nDCG@k** 同时考虑多个相关 passages 是否被检索到以及它们的排序位置。

$$
\mathrm{DCG@k}
=
\sum_{i=1}^{k}
\frac{\mathrm{rel}_i}{\log_2(i+1)}
$$

$$
\mathrm{nDCG@k}
=
\frac{\mathrm{DCG@k}}{\mathrm{IDCG@k}}
$$

其中，$\mathrm{rel}_i$ 表示排名第 $i$ 的 passage 是否相关；本项目使用二元相关性，因此相关 passage 的 $\mathrm{rel}_i=1$，不相关则为 0。IDCG@10 表示将该 query 的所有标准答案 passages 排在最前面时得到的理想 DCG。排名越靠前的正确证据贡献越大，因此 nDCG 可以反映整体排序质量。

三类指标具有互补性：Recall 关注“找回多少”，MRR 关注“第一条正确证据有多靠前”，nDCG 则关注“多条正确证据整体排得如何”。这种组合也能发现一些仅看 Recall 不容易观察到的变化，例如 graph expansion 虽然没有减少召回数量，却可能因为引入噪声而把正确证据推到更后的位置。

本项目不使用整体 accuracy 作为主要指标，因为候选语料中的绝大多数 passages 都与某个 query 无关。在这种高度不平衡的情况下，大量 true negatives 可能使 accuracy 看起来很高，却无法反映系统是否真正找到了所需证据。

## 3. Methods

### 3.1 BM25

BM25 是一种经典的稀疏词法检索方法，根据 query 与 passage 之间的词项重合程度计算相关性。它在词频的基础上加入逆文档频率和文档长度归一化，使稀有词获得更高权重，同时避免重复词和较长 passage 对分数产生过大影响。本项目使用 `k1=1.5`、`b=0.75`，并根据 BM25 分数返回排名前 10 的 passages。

$$
\mathrm{BM25}(d,q)
=
\sum_{t \in q}
\mathrm{IDF}(t)
\cdot
\frac{
f(t,d)(k_1+1)
}{
f(t,d)+k_1\left(1-b+b\frac{|d|}{\mathrm{avgdl}}\right)
}
$$

由于 BM25 主要依赖词面重合，它对实体名称、年份和其他明确关键词较为敏感，因此适合作为 lexical baseline；但当 query 与相关 passage 使用不同表达方式时，它可能难以识别两者之间的语义联系。

### 3.2 Dense retrieval

Dense 检索器使用 `sentence-transformers/all-MiniLM-L6-v2` 分别编码 query 与 passages。所有向量表示做 L2 归一化，因此向量点积等价于余弦相似度；系统按相似度返回前 10 名。由于 passage 语料库在不同实验中保持固定，passage 向量会连同 passage IDs、模型名称与语料库指纹一起缓存。后续 Dense/Hybrid 实验只需重新编码 queries，从而减少重复计算，并便于比较 `top_k`、`alpha` 与融合设置。

Dense retrieval 可以处理改写和类别语义，但也可能把主题相近、实际不支持答案的 passages 排在标准答案 passage 前面；与无需训练且可解释的 BM25 相比，它还需要额外的向量计算、存储空间和模型依赖。

### 3.3 Hybrid retrieval

Hybrid 首先分别取得 BM25 和 Dense 的前 100 个结果，并在两者的候选并集上融合。由于两种分数的尺度不同，系统先分别做 min-max 归一化，再计算：

$$
\mathrm{HybridScore}
=
\alpha \cdot \mathrm{normalized}(\mathrm{BM25Score})
+
(1-\alpha)\cdot \mathrm{normalized}(\mathrm{DenseScore})
$$

最终设置为 `alpha=0.50`、`candidate_k=100`、`top_k=10`。该设计让精确词面证据与语义匹配证据可以相互补充。

### 3.4 Co-occurrence Concept Graph

概念抽取使用 `spaCy en_core_web_sm`，从 queries 和 passages 中提取命名实体与名词短语，并进行小写转换、标点清理、停用词移除和去重。Query concepts 只用于检索时与图节点进行匹配，概念图本身仅由 passage concepts 构建。

概念图是一个无向加权共现图：

- 节点表示归一化后的概念，并记录其出现过的 passage 数 `passage_count`
- 同一 sentence-level passage 中的任意两个概念形成一条边
- 边的 `weight` 表示两个概念共同出现的 passage 数
- 边仅表示概念共现，不代表同义、上下位或因果关系

最终概念图有 17,163 个节点、113,966 条边，平均度为 `13.280429`，最大连通分量包含 16,556 个节点。 `american`、`united states`、`english`、`film`、`song` 和 `university`等高连接度节点表明，该图既包含潜在的有效连接，也可能受到高频泛化概念的影响。

### 3.5 Query Concept Expansion

Query expansion 通过为原 query 补充额外概念，提高其与目标 passages 的匹配机会。本项目先将 query concepts 与概念共现图中的节点匹配，再从相邻节点中选择候选概念加入原 query。其假设是，高强度共现的概念可能提供有助于定位后续证据的 bridge concepts 或其他检索线索。

系统收集 1-hop 或 2-hop 邻居作为 expansion candidates，并根据图连接强度进行排序；若同一候选可通过多条路径到达，只保留最高路径分数。最终选取得分最高的若干概念追加到原 query，再进行 BM25 检索。1-hop 候选分数为边权重；2-hop 分数为：

$$
\mathrm{hop2\_score}
=
\frac{\mathrm{edge\_weight}_1+\mathrm{edge\_weight}_2}{2}
\times
\mathrm{hop\_decay}
$$

其中 `hop_decay=0.5`。候选按分数降序、hop 升序和概念文本排序，选取前 n 个概念直接追加到原 query，再交给同一个 BM25 检索器。最终主要设置为 `hop=1, top_n=3, strategy=edge_weight`。

为减少高频泛化概念对 expansion 的影响，实验还测试了两种变体：

- **Frequency-penalized scoring**：该策略使用 `edge_weight_log_passage_count` 调整候选分数, 降低高频概念的权重，但实验结果没有优于原始 `edge_weight`，因此未作为最终主要设置。

$$
\mathrm{score}
=
\frac{\mathrm{edge\_score}}
{\log(2+\mathrm{passage\_count})}
$$

- **Filtering**：该策略在候选选择阶段过滤 `passage_count` 最高的 1% concepts，共 172 个节点。该策略不会修改原始概念图，也不会删除 query 中已有的概念；如果某个高排名候选被过滤，系统会继续从剩余 candidates 中选择，直到补足 3 个扩展概念。


## 4. Experiments

### 4.1 统一实验设置

所有方法均在同一组 100 条 HotpotQA queries 和共享句子级语料库上进行评估，并使用相同的 qrels 和 `top_k=10`，以保证结果可以直接比较。主要实验设置如下：

| 设置 | 取值 |
|---|---|
| Queries | 100 条 HotpotQA 问题 |
| 语料库 | 4,085 个句子级 passages |
| 正相关 qrels | 243 |
| 最终截断位置 | `top_k=10` |
| BM25 | `k1=1.5`, `b=0.75` |
| Dense | `all-MiniLM-L6-v2`，余弦相似度 |
| Hybrid | `alpha=0.50`, `candidate_k=100` |
| Main Expansion | `hop=1`, `top_n=3`, `strategy=edge_weight` |
| Filtering | 过滤 `passage_count` 排名前 1% 的概念 |

Hybrid 的参数通过敏感性实验确定。固定 `candidate_k=100` 时，`alpha=0.50` 在 Recall@10、MRR@10 和 nDCG@10 上均优于测试的 `0.25` 和 `0.75`；在固定 `alpha=0.50` 后，将 `candidate_k` 从 50 增至 100 可以提高 Recall@10，而继续增加到 200 没有进一步收益。因此最终采用 `alpha=0.50, candidate_k=100`。

### 4.2 Final Main Results

最终主实验结果如下：

| 方法 | Recall@5 | Recall@10 | MRR@10 | nDCG@10 |
|---|---:|---:|---:|---:|
| BM25 | 0.546500 | 0.632333 | 0.755694 | 0.585073 |
| Dense | 0.570333 | 0.653167 | 0.722802 | 0.577069 |
| **Hybrid** | **0.572833** | **0.722333** | **0.787853** | **0.641097** |
| Query Concept Expansion | 0.469000 | 0.601500 | 0.626385 | 0.502265 |
| Filtering Query Expansion | 0.473167 | 0.609000 | 0.596385 | 0.497250 |

Hybrid 在四项指标上均取得最佳结果，说明词法匹配与语义匹配具有明显的互补性。Dense 相比 BM25 提高了 Recall，但 MRR 和 nDCG 略低，说明它能够找回更多相关证据，却不一定能将这些证据排在更靠前的位置。

相比之下，两种 concept-graph query expansion 都没有超过 BM25。Filtering 略微改善了 Recall@5 和 Recall@10，但 MRR@10 和 nDCG@10 进一步下降，说明过滤高频概念虽然减少了部分无关扩展，却没有解决整体排序质量下降的问题。

### 4.3 Query Expansion Ablation

使用原始 `edge_weight` 时，不同 hop 和 top-n 设置的结果如下：

| Hop | Top-n | Recall@10 | MRR@10 | nDCG@10 |
|---:|---:|---:|---:|---:|
| 0 | 0 | 0.632333 | 0.755694 | 0.585073 |
| 1 | 3 | 0.601500 | 0.626385 | 0.502265 |
| 1 | 5 | 0.601500 | 0.565841 | 0.479526 |
| 1 | 10 | 0.540667 | 0.499587 | 0.423297 |
| 2 | 3 | 0.571500 | 0.622524 | 0.488658 |
| 2 | 5 | 0.547333 | 0.582996 | 0.460909 |
| 2 | 10 | 0.494833 | 0.520147 | 0.414668 |

其中 `hop=0, top_n=0` 等价于原始 BM25。所有测试过的 expansion 设置都低于这一 baseline，`hop=1, top_n=3` 是表现最稳定的组合，因此被选为主要设置。

随着 `top_n` 增加，MRR 和 nDCG 整体下降，说明加入更多邻居概念会增加噪声并影响原有排序。2-hop expansion 在相同 `top_n` 下通常也弱于 1-hop，表明更远的图连接并没有带来额外收益。`edge_weight_log_passage_count` 和 Filtering 同样没有改变 query expansion 整体低于 BM25 的结果。

## 5. Analysis

### 5.1 不同 Retrieval Baselines 的表现差异

BM25 作为 lexical baseline，在 MRR@10 和 nDCG@10 上分别达到 `0.755694` 和 `0.585073`，均高于 Dense 的 `0.722802` 和 `0.577069`。这说明基于精确词项匹配的 BM25 更容易把已经匹配到的正确证据排在较前位置。该结果与方法部分的预期一致：当 query 中包含实体名称、年份或较明确的关键词时，词面匹配能够提供较强且稳定的排序信号。与此同时，BM25 的 Recall@10 为 `0.632333`，低于 Dense 的 `0.653167`，也说明它在 query 与证据表达不一致时更容易漏掉相关 passage。

Dense retrieval 的主要优势体现在召回能力上。相比 BM25，其 Recall@10 提高 `0.020834`，表明语义表示能够额外找回一部分词面重合较低的证据。例如，Dense 可以识别 `types of plant` 与 `genus`、`father` 与 `son of` 等表达之间的语义联系。但其 MRR@10 和 nDCG@10 分别下降 `0.032892` 和 `0.008004`，说明语义相近并不总意味着证据真正相关，主题接近但不能直接支持答案的 passages 也可能被排到较前位置。

Hybrid 同时结合 BM25 的词法匹配和 Dense 的语义匹配，在四项指标上均取得最佳结果。相比 BM25，Hybrid 的 Recall@10 提高 `0.090000`，MRR@10 和 nDCG@10 也分别提高 `0.032159` 和 `0.056024`。这说明两类信号具有明显互补性：BM25 保留精确词面证据，Dense 则补充表达不同但语义相关的 passages。例如在 `q_000010` 中，BM25 找到包含 `United States` 的证据，而 Dense 能找回使用 `American` 表达相同含义的另一条证据，Hybrid 因而能够同时保留两类结果。

### 5.2 Graph Expansion 的总体表现

Concept-graph query expansion 整体没有超过 BM25。主要 expansion 设置（`hop=1, top_n=3`）的 Recall@10 比 BM25 低 `0.030833`，MRR@10 和 nDCG@10 分别下降 `0.129309` 和 `0.082808`。逐 query 结果也显示，这并非由少数异常案例造成：在 nDCG@10 上，12 条 query 改善、40 条不变、48 条下降，说明 graph expansion 虽然能帮助部分问题，但更常见的是排序质量下降。

不过，这并不意味着概念图中缺少有用信息。平均 query concept coverage 为 `0.846091`，而 query 与 gold evidence concepts 的直接重合率只有 `0.149021`；加入 1-hop 邻居后，gold concepts 的 recall 提高到 `0.722147`。这说明概念图能够连接到许多原 query 中没有直接出现的相关概念，但 coverage 只能反映这些gold concepts “是否可达”，不能说明它们是否会在具体参数设置下被选入 expansion。

参数实验则显示，扩大 expansion 范围并没有带来更好的表现。`hop=1, top_n=3` 是所有 expansion 设置中最稳定的组合；随着 `top_n` 从 3 增加到 10，MRR 和 nDCG 持续下降，说明加入更多邻居概念容易引入噪声。一个可能的解释是，随着 expansion 范围扩大，最终选中 concepts 中 gold concepts 的 precision 下降，但本项目目前没有直接计算这一指标，因此这里只能作为待验证的解释。2-hop expansion 在相同 `top_n` 下通常也弱于 1-hop，表明更远的图连接可靠性更低。

实验虽然没有证明 graph expansion 能超过 baseline，但仍得到几个有价值的发现：1-hop 通常比 2-hop 更稳定；较大的 `top_n` 更容易引入噪声；单靠共现强度不足以判断哪些邻居真正与当前 query 相关。这些结果也提示，后续可以进一步探索将 graph signal 作为辅助检索信号，而不是直接把扩展概念加入原始 query。

### 5.3 Bridge 和 Comparison Queries 的差异

| 方法 | 问题类型 | N | Recall@10 | MRR@10 | nDCG@10 | Recall@10 差值 | MRR@10 差值 | nDCG@10 差值 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| BM25 | Bridge | 79 | 0.620042 | 0.775141 | 0.579967 | 0.000000 | 0.000000 | 0.000000 |
| 主要扩展 | Bridge | 79 | 0.590506 | 0.656922 | 0.511138 | -0.029536 | -0.118219 | -0.068830 |
| Filtering 扩展 | Bridge | 79 | 0.596835 | 0.625030 | 0.501347 | -0.023207 | -0.150111 | -0.078621 |
| BM25 | Comparison | 21 | 0.678571 | 0.682540 | 0.604278 | 0.000000 | 0.000000 | 0.000000 |
| 主要扩展 | Comparison | 21 | 0.642857 | 0.511508 | 0.468884 | -0.035714 | -0.171032 | -0.135394 |
| Filtering 扩展 | Comparison | 21 | 0.654762 | 0.488624 | 0.481838 | -0.023810 | -0.193915 | -0.122440 |

Graph expansion 在 bridge 和 comparison queries 上都没有超过 BM25，但 comparison queries 的排序指标下降更明显。主要扩展在 bridge queries 上的 nDCG@10 下降 `0.068830`，而在 comparison queries 上下降 `0.135394`；MRR@10 也呈现相同趋势，分别下降 `0.118219` 和 `0.171032`。相比之下，两类 query 的 Recall@10 降幅较为接近，说明二者的主要差异更多体现在正确证据的排序位置，而不是能否被检索到。

一种可能的解释是，comparison query 通常需要同时保留两个实体或属性的证据，如果 expansion 过度偏向其中一侧或引入了无关概念，另一侧证据的排名就可能受到影响。但基于该实验中 comparison query 只有 21 条，这一解释目前只能作为描述性推测，不能进一步得出 comparison queries 普遍更不适合 graph expansion。

### 5.4 High-frequency Concepts 控制策略的影响

基于 graph expansion 结果，本项目认为 `american`、`film`、`university` 等高频 hub concepts 很可能是一个重要的噪声来源。为降低这类高频概念对 expansion candidate 排序的干扰，本项目测试了两种策略：

- **edge_weight_log_passage_count**：在 expansion candidates 排序时，根据 `passage_count` 对高频概念降权，再选 top-n
- **filtering**：在选 top-n 前，直接移除 `passage_count` 排名前 1% 的高频候选，再从剩余 candidates 中选择

在主要扩展设置（`hop=1, top_n=3`）下，`edge_weight_log_passage_count` 的 Recall@10、MRR@10 和 nDCG@10 均低于原始 `edge_weight` 的 `0.601500`、`0.626385` 和 `0.502265`，差值分别为 `-0.010000`、`-0.055139` 和 `-0.031601`。这说明根据 `passage_count` 对高频概念进行降权，并没有改善当前扩展设置的检索表现。

Filtering 的结果则呈现不同趋势。Recall@10 从 `0.601500` 提高到 `0.609000`；但 MRR@10 从 `0.626385` 降至 `0.596385`，nDCG@10 也从 `0.502265` 降至 `0.497250`。在扩展概念因 Filtering 而发生变化的 79 条 query 中，18 条 nDCG@10 改善、38 条不变、23 条下降。这说明 Filtering 能略微帮助系统找回更多 gold passages，但并没有改善它们在 top-10 中的整体排序，甚至会使部分原本排名较高的正确证据下移。

综合来看，两种策略都没有稳定改善图扩展。这说明 `passage_count` 虽然可以用于识别高频 hub concepts，但不能直接反映一个 concept 与当前 query 的相关性。高频概念可能仍是有效线索，而降权或过滤后补入的候选也未必更加相关。因此，仅依靠概念频率不足以解决 expansion candidates 的语义相关性问题。

### 5.5 Positive and Negative Cases

为进一步解释前面的总体结果，本节选取一个成功案例和三个具有不同机制的失败案例。完整的案例分析见单独的 final_case_analysis.md 。

**Positive case — `q_000026`**  
**Query:** *Who was the writer of These Boots Are Made for Walkin' and who died in 2007?*  
主要扩展加入 `nancy sinatra`、`producer` 和 `song` 后，`Lee Hazlewood::0` 的排序从 106 上升到 9，Recall@10 从 `0.500` 提高到 `1.000`，nDCG@10 从 `0.387` 提高到 `0.571`。这个案例说明，当 expansion concepts 能提供与下一跳证据相关的桥接线索时，图扩展可以补回 BM25 原本遗漏的证据。

**Negative case 1 — `q_000034`**  
**Query:** *Are Freakonomics and In the Realm of the Hackers both American documentaries?*  
主要扩展加入 `actor`、`american animated television series` 和 `july` 后，两条 gold passages 从排序 2 和 3 降至排序 13 和 26，Recall@10 从 `1.000` 降至 `0`。这个案例展示了明显的 query drift：无关或泛化的 expansion concepts 会破坏原本较好的 BM25 排序。

**Negative case 2 — `q_000057`**  
**Query:** *D1NZ is a series based on what oversteering technique?*  
关键 concept `oversteering technique` 没有匹配到概念扩展图里，因而选出 `david slack`、`dc entertainment` 和 `english` 等无关 expansion concepts。`D1NZ::0` 的排序从 1 降至 6，MRR@10 从 `1.000` 降至 `0.167`。这说明关键 query concept 无法形成正确起始概念时，扩展容易沿错误方向传播。

**Negative case 3 — `q_000010`**  
**Query:** *Are Local H and For Against both from the United States?*  
图中有用的 `american` 与 `local h` 和 `united states` 都存在连接，但边权重较低，因此没有进入 top-3；系统反而选择了 `united kingdom`、`canada` 和 `president`。`Local H::0`的排序从 37 进一步下降到 74，Recall@10 仍为 `0.500`。这个案例说明共现强度与 query 层面的语义相关性并不总是一致，更高的边权重不一定代表更有用的 expansion concept。

这些案例对前面的**总体结果**提供了更具体的解释。前面的分析表明，当原 query 缺少直接匹配下一跳证据的词面线索，而 graph expansion 能提供有效的桥接线索时，query 更可能从 expansion 中受益，`q_000026` 就体现了这一情况。相反，当扩展引入与当前 query 不够相关的概念时，更容易产生 query drift：`q_000034` 展示了泛化或无关概念带来的影响，`q_000057` 反映了错误起始概念的问题，而 `q_000010` 则说明共现强度与语义相关性并不总是一致。这些案例共同说明，graph expansion 是否有效，很大程度上取决于系统能否从候选邻居概念中稳定选出真正与当前 query 语义相关的概念。

## 6. Limitation & Future Direction

1. **数据规模有限。** 本项目仅选取 HotpotQA Dev set (distractor) 中的 100 条 queries 进行实验，而该 split 共包含 7,405 条 queries。因此，目前结果只能反映这一小规模样本上的表现，不能直接外推到完整 HotpotQA。未来可以扩大 query 数量，以进一步验证方法的稳定性。

2. **概念抽取仍存在误差。** 当前方法使用 spaCy 的命名实体和名词短语进行概念抽取，但仍会提取出过于泛化或过长的短语，同时存在别名与词形未统一、字符处理错误等问题，可能影响 query concepts 与图节点的匹配。未来可以改进概念归一化和实体识别方法。

3. **概念图只编码共现关系。** 当前概念图仅根据 concepts 在同一 passage 中的共现关系建立连接，因此会产生与具体 query 无关的节点和边，尤其是由泛化、高频概念形成的连接。图中也不包含边类型、方向或语义等价关系，因此难以区分有效关系与图噪声。未来可以加入更多语义关系信息，以提高图结构的有效性。

4. **扩展候选的排序策略仍较简单。** 当前方法主要依据边权重和概念频率对 expansion candidates 进行排序，但这些信号不能直接反映候选概念与当前 query 的相关性，因此排在前面的概念不一定最适合作为扩展。未来可以加入 query-aware reranking -- 结合 query 与候选概念之间的语义相关性，对候选排序进一步优化。

5. **参数搜索范围有限。** 本项目只测试了 1/2 hop、`top_n=3/5/10`、两种候选计分策略和一种 filtering 设置，因此无法确定其他参数组合是否会得到不同结果。未来可以扩大参数搜索范围，并进一步比较不同设置下的稳定性。

6. **对图扩展失败机制的量化分析仍然有限。** 当前实验能够通过 Recall、MRR、nDCG 和案例分析观察 graph expansion 的效果及 query drift，但没有直接量化所选扩展概念本身的质量。例如，本项目没有计算选中 concepts 与标准证据中的 concepts 之间的 precision 和 recall，因此“扩大 expansion 范围会降低扩展概念的 precision”目前仍只是基于实验趋势提出的解释。未来可以加入 expansion-level 诊断，直接衡量不同参数下扩展概念的相关性，更准确地分析性能变化的来源。

## 7. Conclusion

本项目在 HotpotQA 的 100 条 queries 上比较了 BM25、Dense、Hybrid 以及基于概念共现图的 query expansion。实验中，Hybrid 在 Recall@5、Recall@10、MRR@10 和 nDCG@10 上均取得最高结果，说明在当前设置下，BM25 的词法匹配与 Dense retrieval 的语义匹配能够形成互补。相比之下，Dense 虽然提高了 Recall，但排序指标略低于 BM25，表明找回更多相关证据并不一定意味着能够将其排在更靠前的位置。

基于 BM25 的 concept-graph query expansion 在所有参数设置下都没有超过 BM25、Dense 和 Hybrid 三种 baselines。1-hop、`top_n=3` 是相对最稳定的设置，而更大的 `top_n` 和 2-hop expansion 整体表现更差；基于概念频率的降权和 filtering 也没有稳定改善结果。案例分析进一步表明，graph expansion 在能够提供有效桥接概念时可能帮助找回遗漏证据，但无关或泛化概念、错误的起始概念，以及共现强度与语义相关性不一致都可能导致排序下降。

**因此，当前实验并不能支持“直接将图邻居概念加入 query 可以改善 evidence retrieval”这一结论，但说明概念图中仍包含部分有用的连接信息，后续可以进一步研究如何更准确地选择和利用这些 graph signals。**

## Evidence Index

- 最终主要结果：[`results/week7_final_report/final_main_results.csv`](results/week7_final_report/final_main_results.csv)
- 最终案例：[`results/week7_final_report/final_case_studies.md`](results/week7_final_report/final_case_studies.md)
- BM25、Dense 与 Hybrid 案例：[`case_studies/week3_case_study.md`](case_studies/week3_case_study.md)
- 概念图统计与覆盖率：[`results/week4_graph/week4_coverage_diagnostics.md`](results/week4_graph/week4_coverage_diagnostics.md)
- Query expansion 参数对比：[`results/week5_query_expansion/week5_query_expansion_parameter_comparison.md`](results/week5_query_expansion/week5_query_expansion_parameter_comparison.md)
- Filtering 消融：[`results/week6_ablation/week6_ablation_summary.md`](results/week6_ablation/week6_ablation_summary.md)
- 逐 query 稳定性：[`results/week6_query_level_stability/week6_query_delta_summary.md`](results/week6_query_level_stability/week6_query_delta_summary.md)
- 问题类型分组结果：[`results/week6_query_type_breakdown/week6_query_type_summary.md`](results/week6_query_type_breakdown/week6_query_type_summary.md)
- 复现检查：[`results/week6_reproduction/week6_experiment_reproduction_report.md`](results/week6_reproduction/week6_experiment_reproduction_report.md)

## References

- Asai, A. et al (2020). Learning to retrieve reasoning paths over Wikipedia graph for question answering. International Conference on Learning Representations.

- Xiong, W.et al(2021). Answering complex open-domain questions with multi-hop dense retrieval. International Conference on Learning Representations.
