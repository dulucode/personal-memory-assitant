# 跨环境排序稳定性修复

本次处理团队跨语言本地 E5 检索的第一名波动；个人记忆向量检索、生成模型和用户数据格式不变。模型仍为经校验的 `intfloat/multilingual-e5-small` 公共 INT8 ONNX 文件，没有更换模型、增加 API 或重新生成付费回答。

## 原因与复现

旧版一次混合编码最多 32 个片段。动态 INT8 的激活量化范围取决于输入张量，长短文本混批也会改变 padding；一条资料与哪些其他资料一起计算，影响其向量。资料顺序、缓存命中和淘汰决定本次实际混批成员，所以即使固定模型与线程，同机也可能改变第一名。这个问题不能单靠固定随机种子或对最终列表排序解决。[ONNX 动态量化定义](https://onnx.ai/onnx/operators/onnx__DynamicQuantizeLinear.html)、[ORT 动态量化说明](https://onnxruntime.ai/docs/performance/model-optimizations/quantization.html)。

修改前同机离线诊断：516 条固定合成资料、16 道干扰题；正序 Hit@1 为 87.50%，倒序 75.00%，随机顺序 81.25%，三个场景 Recall@8 均为 100%。保持旧混批方式、仅开启 x64 精度选项，仍复现相同的波动。因此量化指令兼容选项本身没有修复批次依赖。

另外，旧版将相似度保留六位后用随机数据库 ID 处理同分；不同数据库重建时，即使得分相同，也可能让不同内容先后换位。

## 代码调整

- 每个片段独立推理与 padding，向量仅由该片段及固定模型决定；缓存不再改变其他资料的编码。保留窗口切分和有界版本缓存。
- 开启 ORT 确定性计算和 `session.x64quantprecision=1`，降低非 VNNI x64 的 U8S8 饱和风险；这个设置有额外计算代价，并不保证任意硬件的浮点结果完全相同。[ORT 选项定义](https://github.com/microsoft/onnxruntime/blob/main/include/onnxruntime/core/session/onnxruntime_session_options_config_keys.h)、[确定性计算接口](https://onnxruntime.ai/docs/api/python/api_summary.html)。
- 用 float64 归约计算相似度，保留既有六位精度；同分先按源内容 SHA256，再按 ID 排序，避免不同内容由随机 ID 决定顺序。完全相同的副本仍可按 ID 区分。
- 编码策略升级为 `team-local-e5-independent-v2`，缓存键含策略版本；运行中的服务需重新加载代码。来源摘录、版本及当前成员权限仍由原生产入口重新核验。

## 排序与正确率分别验收

新脚本直接调用真实本地编码与语义检索入口：原有独立双语集 1,012 条资料 / 24 题，干扰集 516 条 / 16 题。六种场景分别重新建立模型会话和随机分配资料 ID：正序、倒序、打乱、预热三分之一缓存、淘汰缓存、重启后改单线程。每题检查完整前八名，合计 240 次检索；与固定指纹不一致就失败，不能通过只比较平均分掩盖换位。

本机六种场景结果：

| 数据集 | 第一名命中率 | Recall@8 | 前八名换位 |
|---|---:|---:|---:|
| 原有独立双语 24 题 | 100% | 100% | 0 |
| 高相似干扰 16 题 | 81.25% | 100% | 0 |

生产团队入口另行评测结果与上述命中率一致，两个集合的原文证据 Recall@8 均为 100%。原有双语验收阈值保持原值；干扰集原来未设 Hit@1 门槛，现在恢复为 81.25%，并额外强制检查完整排序指纹。没有将 gold 改成模型当前的第一名。

仍排错的是 `challenge-q-10`（交通补助与餐补）、`challenge-q-12`、`challenge-q-13`（复核与初检）。稳定性修复没有解决这三题的语义区分能力，亦不能将同机原先偶然出现的 87.5% 宣称为稳定质量。本轮没有用新模型答案重新测全文 Faithfulness。

额外与上一个版本的 CI 原始报告逐题对比，88 题的多规模主评测也存在一项退步：`s-1`（南方小组值守补贴）在四种规模、两种干扰下都从第 1 名降至第 2 名。共影响 4,224 行当前策略指标中的 48 行，均为同一道题的八种配置、六个 K；其 K≥3 的召回不变，但 MRR 从 1 降至 0.5，NDCG 从 1 降至约 0.631。其余指标行与上个 CI 结果相同。既有质量门槛通过不能代替这一逐题退步披露；这次修复不能称为“所有质量指标无回归”。对照产物为 `build/team-rank-stability/full-rag-comparison.json`。

## 持续检查与复现

```powershell
python scripts/evaluate_team_rank_stability.py --output build/team-rank-stability/replay --check
python scripts/evaluate_team_cross_language.py --output build/team-rank-stability/original --check
python scripts/evaluate_team_cross_language.py --challenge --output build/team-rank-stability/challenge --check
python scripts/quality_gate.py
```

需要预先安装 `backend/requirements-semantic.txt` 并准备校验通过的本地模型。运行过程禁止网络连接和付费模型调用；只使用合成资料。排序重放不写用户数据库；生产入口评测使用 `build/` 中的临时独立账号与数据库。

`qa/team-rank-stability-baseline.json` 固定数据指纹和两个集合的逐题前八名指纹；完整门禁及 GitHub Windows CI 执行同一验证。报告保留运行时、架构、ORT 构建信息、编码参数、逐题得分、来源顺序和窗口，以定位下一次跨环境差异。不得遇到 CI 不一致就自动重写预期指纹。

本机诊断产物为 `build/rank-stability-diagnosis.json`；修复后排序、质量及全量检查分别在 `build/team-rank-stability/` 与 `build/quality/`，未提交到源码仓库。推理精度选项的代价和冷启动需结合报告判断，不能把 16/24 题的耗时当作线上容量。该验收范围为实际运行的 CPU 环境与这两个固定开发集合，不代表所有 CPU、所有资料、所有 K 的跨平台数值等价。
