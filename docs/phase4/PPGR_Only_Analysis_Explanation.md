# PPGR-Only Model: Reranking Analysis & Adaptation Insights

## 问题 1: PPGR-only模型是否做了rerank？

**答案：是的，已经做了rerank！**

### 工作流程：

1. **输入数据**：`phase4_ppgr_all.parquet` 
   - 这是 Phase 3 检测结果（已经经过 quality gates 过滤）
   - 包含 1026 个事件（716 TP, 310 FP）
   - 每个事件都有提取好的 PPGR 特征

2. **ML Reranking**：
   ```python
   # 对每个事件用PPGR-only模型评分
   prob_ppgr = ppgr_only_model.predict_proba(X_ppgr)[:, 1]  # 得到0-1的概率
   
   # 根据不同阈值过滤
   filtered = phase4_df[phase4_df['ppgr_only_prob'] >= threshold]
   ```

3. **结果**：
   - Baseline (Phase 3, 无 rerank): Precision = 0.698 (716 TP / 1026 events)
   - 经过 PPGR-only rerank (threshold=0.5): Precision = 0.743, F1 = 0.836
   - **Precision 提升：+4.5%** （虽然没有 macro-based 模型的+19.5%那么大，但仍然是改进）

### 对比：

| Model Type | Features | Baseline Precision | After Rerank (thresh=0.5) | Improvement |
|------------|----------|-------------------|---------------------------|-------------|
| **Macro-based** | PPGR + matched_carbs/calories/protein | 0.698 | 0.921 | +22.3% |
| **PPGR-only** | PPGR only (9 features) | 0.698 | 0.743 | +4.5% |

---

## 问题 2: 为什么PPGR-only的per-participant adaptation改善也很小？

### 观察到的结果：

- **各组F1范围**：仅 0.026 (2.6%)
- **潜在改进**：+0.003 F1 (0.4%)
- **各组最优阈值**：
  - Healthy: 0.6 (F1=0.831)
  - Pre-Diabetes: 0.5 (F1=0.855)  
  - Diabetes: 0.5 (F1=0.829)
  - Global: 0.5 (F1=0.836)

### 发现：各组PPGR特征确实有显著差异！

**实际数据观察**：
- **delta_peak**: Healthy (57 mg/dL) vs Diabetes (89 mg/dL) - **差异56%**
- **baseline_glucose**: Healthy (120 mg/dL) vs Diabetes (162 mg/dL) - **差异35%**
- **iauc_0_120**: Healthy (2918) vs Diabetes (5421) - **差异86%**
- **confidence_score**: Healthy (0.73) vs Diabetes (0.82) - 也有差异

### 那么，为什么adaptation改善还是很小？

#### 原因 1: **全局模型已经学到了组间差异**

虽然各组PPGR特征分布不同，但全局模型**已经使用了这些特征**（包括`baseline_glucose`），所以它能自动适应不同组：
- `baseline_glucose` 本身就能很好地区分组别（Healthy=120 vs Diabetes=162）
- 模型学习到的规则可能是：**"对于baseline_glucose高的组（Diabetes），需要更高的delta_peak才认为是真餐"**
- 这种适应性已经被编码在全局模型的参数中了

#### 原因 2: **TP/FP的差异 > 组间差异**

即使各组PPGR特征分布不同，但**"真餐 vs 误检"的区分模式在不同组间可能相似**：
- 真餐：通常有合理的delta_peak、iauc、TTP
- 误检：通常delta_peak异常高/低，或TTP不合理
- **这种区分模式在不同组间是一致的**，所以全局模型已经足够

#### 原因 3: **阈值差异很小，模型输出相似**

各组的最优阈值非常接近（0.5 vs 0.6），说明：
- 虽然输入PPGR特征有差异，但模型输出的**概率分布在各组间相似**
- 全局模型已经将组间差异"内部化"了
- 不需要大幅调整阈值来适应不同组

**这证明全局模型的设计是成功的**：它能从PPGR特征中学习到组间差异，并将其转化为统一的概率输出。

#### 原因 4: **Phase 3 Quality Gates 的影响**

Phase 3的quality gates已经过滤掉了：
- 极端异常的PPGR模式
- Baseline过高的事件（`max_baseline_delta=35`）
- 低置信度的事件（`confidence_threshold=0.45`）

**保留的事件**：主要是"清晰可见的餐后反应"
- 这些事件在不同组间可能有相似的"真餐特征"
- 组间差异主要体现在**强度**（delta_peak, iauc），而不是**模式**（是否像真餐）

### 验证假设：检查各组PPGR特征的分布差异

让我们检查一下各组PPGR特征的分布是否有显著差异：

```python
# 如果各组PPGR特征分布差异很小 → adaptation改善小是合理的
# 如果各组PPGR特征分布差异很大 → adaptation改善小可能因为模型已经学到了这些差异
```

---

## 对比：Macro-based vs PPGR-only 的 Rerank 效果

### Macro-based Model (有营养记录)

**为什么改善大 (+19.5%)**：
- `matched_carbs`, `matched_protein` 是**强信号**
- 模型学习到："有营养记录的事件更可能是真餐"
- 这是一个简单的规则，模型很容易学到
- 但需要 meal logs，不符合"仅CGM检测"的目标

### PPGR-only Model (仅CGM数据)

**为什么改善较小 (+4.5%)**：
- 只能从PPGR模式中学习
- PPGR模式在TP/FP之间的区分度本身就比"有无营养记录"弱
- 但仍然有改善，说明PPGR特征确实能提供有用信息
- **符合研究目标**：纯CGM检测

---

## 结论与建议

### 关于 Rerank：
✅ **PPGR-only模型确实做了rerank**
- 将Phase 3的 Precision 从 0.698 → 0.743 (+4.5%)
- 这是一个**有效的改进**，虽然不如macro-based模型那么强
- 但符合"仅从CGM数据检测"的研究目标

### 关于 Adaptation：
❌ **Per-participant adaptation 不是必需的**
- 改善太小（+0.4% F1）
- 各组最优阈值已经很接近
- 全局模型已经足够好

**可能的例外情况**：
- 如果某些组的数据量很少，可能需要adaptation来避免overfitting
- 如果未来有新的参与者群体（如Type 1 Diabetes），可能需要重新评估

### 实用建议：

**对于PPGR-only模型**：
1. 使用全局模型 + 全局阈值 0.5
2. 如果需要微调，可以尝试组特定阈值（但不期望大幅改进）
3. 专注于提高PPGR特征的提取质量，而不是adaptation

**对于Macro-based模型**：
- 用于回顾性分析时可以提供更大的改进
- 但需要明确说明：模型需要营养记录作为输入

