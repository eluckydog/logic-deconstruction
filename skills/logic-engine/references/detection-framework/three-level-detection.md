# 三层检测框架（Three-Level Detection Framework）

基于USC逻辑谬误识别框架的三层检测体系，实现从粗粒度到细粒度的逻辑漏洞识别。

---

## 框架概述

三层检测框架采用渐进式识别策略，从是否存在漏洞开始，逐步精确到具体谬误类型。

```
第一层：漏洞存在性检测（是否存在逻辑漏洞？）
    ↓ 是
第二层：大类分类检测（属于哪类谬误？）
    ↓ 确定类别
第三层：具体类型识别（具体是哪种谬误？）
```

---

## 第一层：漏洞存在性检测

### 检测目标
判断论证中是否存在逻辑漏洞，而非所有论证都存在问题。

### 检测指标

#### 1. 结构完整性检查
- **指标**：论证结构是否完整
- **评分**：0.0-1.0
- **判定标准**：
  - 有明确的主张（Claim）
  - 有支持主张的论据（Premises）
  - 有推理链条（Reasoning Chain）

#### 2. 逻辑连贯性检查
- **指标**：推理是否连贯
- **评分**：0.0-1.0
- **判定标准**：
  - 论据与结论相关
  - 推理步骤合理
  - 无明显跳跃

#### 3. 前提可靠性检查
- **指标**：前提是否可靠
- **评分**：0.0-1.0
- **判定标准**：
  - 前提有证据支持
  - 无明显谬误
  - 隐含前提合理

### 漏洞判定规则
```
存在漏洞 IF：
  结构完整性 < 0.6 OR
  逻辑连贯性 < 0.6 OR
  前提可靠性 < 0.6
```

### 输出格式
```json
{
  "has_fallacies": true,
  "confidence": 0.75,
  "structural_integrity": 0.65,
  "logical_coherence": 0.55,
  "premise_reliability": 0.60,
  "overall_score": 0.60
}
```

---

## 第二层：大类分类检测

### 谬误类别体系

#### 1. 形式谬误（Formal Fallacies）
**特征**：
- 推理形式本身错误
- 与前提真值无关
- 结构性缺陷

**典型模式**：
- 循环论证
- 错误二分法
- 肯定后件
- 否定前件
- 中项不周延

**识别策略**：
- 分析论证结构
- 识别条件推理模式
- 检查逻辑形式

#### 2. 非形式谬误（Informal Fallacies）
**特征**：
- 内容或语境错误
- 与语言、心理相关
- 多样性强

**典型模式**：
- 幸存者偏差
- 因果混淆
- 诉诸权威
- 诉诸情感
- 以偏概全

**识别策略**：
- 分析论证内容
- 检查证据质量
- 识别心理诉求

#### 3. 修辞谬误（Rhetorical Fallacies）
**特征**：
- 语言表达策略
- 情感操控
- 转移焦点

**典型模式**：
- 情感操控
- 红鲱鱼
- 稻草人
- 人身攻击
- Whataboutism

**识别策略**：
- 分析修辞手法
- 识别情感诉求
- 检查焦点转移

#### 4. 结构谬误（Structural Fallacies）
**特征**：
- 论证结构问题
- 逻辑链条断裂
- 前提缺失

**典型模式**：
- 前提缺失
- 跳跃推理
- 结构不完整
- 循环依赖

**识别策略**：
- 分析论证结构
- 检查逻辑链条
- 识别隐含前提

### 分类算法

#### 特征提取
```python
def extract_features(argument):
    return {
        'structure': analyze_structure(argument),
        'content': analyze_content(argument),
        'rhetoric': analyze_rhetoric(argument),
        'premises': extract_premises(argument),
        'conclusion': extract_conclusion(argument)
    }
```

#### 分类模型
```
Input: 特征向量
Process: 多分类器
Output: 谬误类别 + 置信度

Categories:
  - Formal: 形式谬误
  - Informal: 非形式谬误
  - Rhetorical: 修辞谬误
  - Structural: 结构谬误
```

### 输出格式
```json
{
  "fallacy_category": "informal",
  "category_confidence": 0.85,
  "category_evidence": [
    "依赖个人经验而非统计数据",
    "样本量不足",
    "过度概括"
  ],
  "possible_subtypes": [
    "hasty_generalization",
    "anecdotal_evidence",
    "sweeping_generalization"
  ]
}
```

---

## 第三层：具体类型识别

### 识别流程

#### 步骤1：模板匹配
- 使用谬误模板库
- 提取关键槽位信息
- 计算匹配度

#### 步骤2：特征验证
- 验证关键特征
- 检查识别指标
- 评估上下文一致性

#### 步骤3：置信度计算
- 综合多个指标
- 计算最终置信度
- 生成置信度报告

### 模板匹配算法

#### 匹配指标
1. **结构匹配度**（Structure Match, 0.0-1.0）
   - 论证结构与模板结构的一致性

2. **语义匹配度**（Semantic Match, 0.0-1.0）
   - 语义层面的匹配程度

3. **槽位填充度**（Slot Filling, 0.0-1.0）
   - 关键槽位的可填充程度

4. **上下文一致性**（Context Consistency, 0.0-1.0）
   - 与上下文的一致性

#### 综合置信度计算
```python
def calculate_confidence(matches):
    weights = {
        'structure': 0.3,
        'semantic': 0.3,
        'slot_filling': 0.2,
        'context': 0.2
    }
    
    confidence = sum(
        matches[key] * weights[key]
        for key in weights
    )
    
    return confidence
```

### 置信度等级

- **高置信度**（0.8-1.0）：明确匹配，高确定性
- **中置信度**（0.6-0.8）：可能匹配，中等确定性
- **低置信度**（0.4-0.6）：模糊匹配，低确定性
- **不确定**（<0.4）：无法确定，需要人工审查

### 输出格式
```json
{
  "fallacy_type": "hasty_generalization",
  "type_confidence": 0.92,
  "confidence_breakdown": {
    "template_match_score": 0.95,
    "slot_filling_score": 0.88,
    "context_consistency": 0.93,
    "feature_verification": 0.90
  },
  "template_match": {
    "template_name": "hasty_generalization_template",
    "matched_slots": {
      "sample": "我认识的三个程序员",
      "sample_size": 3,
      "population": "所有程序员",
      "generalized_conclusion": "程序员都不善于社交"
    },
    "problematic_step": "从个体样本→全称命题的过度概括"
  },
  "counter_examples": [
    "很多程序员社交能力很强",
    "社交能力因人而异，不因职业而决定"
  ]
}
```

---

## 端到端检测流程

### 完整流程图
```
输入：论证文本
  ↓
[预处理]：文本清理、句子分割
  ↓
[结构分析]：识别论证结构、提取关键元素
  ↓
┌─────────────────────────────────┐
│ 第一层：漏洞存在性检测           │
│ - 结构完整性检查                │
│ - 逻辑连贯性检查                │
│ - 前提可靠性检查                │
└─────────────────────────────────┘
  ↓
判定：是否存在漏洞？
  ↓ 否 → 输出：无漏洞报告
  ↓ 是
┌─────────────────────────────────┐
│ 第二层：大类分类检测             │
│ - 特征提取                      │
│ - 类别分类                      │
│ - 证据收集                      │
└─────────────────────────────────┘
  ↓
确定：谬误类别
  ↓
┌─────────────────────────────────┐
│ 第三层：具体类型识别             │
│ - 模板匹配                      │
│ - 特征验证                      │
│ - 置信度计算                    │
└─────────────────────────────────┘
  ↓
输出：详细分析报告
```

### 伪代码实现
```python
def detect_fallacies(argument):
    # 预处理
    processed = preprocess(argument)
    
    # 结构分析
    structure = analyze_structure(processed)
    
    # 第一层：漏洞存在性检测
    level1_result = level1_detection(structure)
    if not level1_result['has_fallacies']:
        return {
            'has_fallacies': False,
            'message': '未发现明显的逻辑漏洞'
        }
    
    # 第二层：大类分类检测
    level2_result = level2_detection(structure)
    category = level2_result['fallacy_category']
    
    # 第三层：具体类型识别
    level3_result = level3_detection(
        structure, 
        category
    )
    
    # 综合结果
    result = {
        'has_fallacies': True,
        'detection_results': {
            'level1': level1_result,
            'level2': level2_result,
            'level3': level3_result
        },
        'overall_confidence': level3_result['confidence'],
        'recommendations': generate_recommendations(
            level3_result
        )
    }
    
    return result
```

---

## 性能优化

### 早期终止策略
- 如果第一层检测无漏洞，立即终止
- 如果第二层分类置信度低，标记为不确定
- 避免不必要的计算

### 缓存机制
- 缓存常见论证模式的识别结果
- 重用预处理结果
- 加速模板匹配

### 并行处理
- 不同谬误类别的检测可以并行
- 模板匹配可以批量进行
- 提高整体效率

---

## 评估指标

### 准确率（Accuracy）
```
Accuracy = (TP + TN) / (TP + TN + FP + FN)
```

### 精确率（Precision）
```
Precision = TP / (TP + FP)
```

### 召回率（Recall）
```
Recall = TP / (TP + FN)
```

### F1分数（F1-Score）
```
F1 = 2 * (Precision * Recall) / (Precision + Recall)
```

---

## 误差分析

### 常见错误类型

1. **误报（False Positive）**
   - 原因：过于严格的检测标准
   - 对策：调整阈值，增加上下文考虑

2. **漏报（False Negative）**
   - 原因：复杂论证难以识别
   - 对策：增强特征提取，优化模型

3. **分类错误**
   - 原因：类别边界模糊
   - 对策：细化类别定义，增加多标签支持

---

## 持续改进

### 数据收集
- 收集新的谬误案例
- 标注真实世界论证
- 丰富训练数据

### 模型优化
- 定期更新检测模型
- 调整特征权重
- 优化算法参数

### 用户反馈
- 收集用户反馈
- 分析误判案例
- 持续改进系统

---

## 参考文献

1. USC Logical Fallacy Identification Framework
2. Flee the Flaw: Template-based Logical Fallacy Detection (ACL 2024)
3. Argumentation Mining: State of the Art and Emerging Trends
4. Walton, D. (1996). Argumentation Schemes for Presumptive Reasoning