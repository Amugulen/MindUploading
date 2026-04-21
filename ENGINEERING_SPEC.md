# 人格建模工程规格

本文件是 DIGITAL_TWIN_STRATEGY.md 的工程落地方案。

---

## 四大输入支柱

### 支柱一：前史 (Pre-history)

**目标：** 还原用户使用本系统之前的人格底色。

**为什么不能做成户口调查：**
问卷式提问（姓名、年龄、爱好）只能得到社交名片式的信息。真正有价值的是用户的故事——故事中隐含了价值判断、情绪模式、人际边界。

**工程方案：心理侧写式引导对话**

采用临床心理学中"半结构化访谈"的思路。AI 预设一棵问题树，但不按顺序问，而是根据用户的回答动态追问。

问题树结构：

```
第一层：生活史锚点
├── 成长环境 → "你小时候家里一般怎么处理冲突？"
├── 关键转折 → "你人生中有没有某个时刻之后觉得自己变了？"
├── 重要关系 → "谁对你影响最大？他/她是什么样的人？"
└── 自我认知 → "你觉得别人对你最大的误解是什么？"

第二层：价值探测（根据第一层回答动态生成）
├── 如果用户提到家庭冲突 → 追问冲突处理方式、情绪反应
├── 如果用户提到某个人 → 追问这个人如何影响了你的价值观
└── 如果用户回避某个话题 → 记录回避行为本身（也是人格信号）

第三层：模式总结
├── AI 给出初步侧写 → "根据你说的，你似乎是一个..."
├── 用户纠正 → "不对，我其实是..."
└── 纠正内容比初始回答更有价值
```

**输出格式：**

每次前史对话产出两个文件：
1. `data/prehistory/session_{date}.jsonl` — 原始对话记录
2. `data/prehistory/profile_draft_{date}.json` — AI 生成的侧写草稿

侧写草稿结构：
```json
{
  "session_id": "prehistory_20260419",
  "timestamp": "ISO时间",
  "life_anchors": [
    {
      "period": "童年",
      "narrative": "用户原话摘要",
      "inferred_traits": ["回避冲突", "观察者角色"],
      "confidence": "medium",
      "evidence": "用户说'我小时候爸妈吵架我都躲在房间里'"
    }
  ],
  "value_map": {
    "autonomy": {"importance": "high", "evidence": "..."},
    "loyalty": {"importance": "high", "evidence": "..."},
    "honesty": {"importance": "medium", "evidence": "..."}
  },
  "blind_spots_detected": [
    "用户在谈到亲密关系时明显话变少，可能是敏感区域"
  ],
  "needs_followup": [
    "没有谈到职业选择背后的驱动力",
    "对'失败'的定义还不清楚"
  ]
}
```

**SKILL 需求：** 需要一个 `/persona-prehistory` SKILL，内置心理学引导话术和问题树逻辑。

---

### 支柱二：日记 (Diary)

**目标：** 让用户以自然书写的方式持续输入生活和内心状态。

**为什么不用被动采集替代：**
被动采集抓到的是行为表面，日记记录的是用户对事件的主观解读——同一件事，不同人格的人日记写法完全不同。这个"写法"本身就是人格数据。

**工程方案：**

日记不做复杂分类，只在写入时自动标记几个维度：

```json
{
  "id": "diary_uuid",
  "timestamp": "ISO时间",
  "source": "diary",
  "type": "diary",
  "content": {
    "text": "用户原文",
    "word_count": 320
  },
  "auto_analysis": {
    "topics": ["工作", "人际"],
    "emotional_tone": "frustrated",
    "emotional_intensity": 7,
    "self_vs_other_focus": "self",
    "thinking_style": "analytical",
    "unspoken_subtext": "对同事的处理方式不满但没有直接表达"
  },
  "tags": []
}
```

`auto_analysis` 由 AI 在写入时自动生成，用户可以看到并修正。

**关键设计：**
- 日记写入界面极简——打开就写，没有分类选择、标签选择等阻力
- AI 分析在后台异步完成，不打断写作
- 定期（如每周）AI 生成"周人格报告"：这周的情绪趋势、反复出现的主题、与之前的对比

**存储：** `data/diary/{year}/{month}/{date}.jsonl`

---

### 支柱三：他者 (Others' Perspective)

**目标：** 获取用户自我认知盲区的信息。

**为什么重要：**
每个人都有"自我叙事偏差"——你觉得自己很随和，但朋友觉得你其实挺固执。这种差异是人格建模最容易缺失的部分。

**工程方案：结构化他者问卷**

核心思路：用户邀请信任的人填写一份关于自己的问卷。

**实现方式（Phase 1 本地版）：**

生成一份独立的问卷文件（HTML 或 Markdown），用户通过微信/邮件发给对方，对方填完后把文件发回来，用户导入系统。

**问卷设计原则：**
1. 不问隐私（不问"他做过什么"），只问模式（"他通常怎么反应"）
2. 用选择题+短补充的方式降低门槛
3. 根据关系类型出不同的问卷（伴侣版/朋友版/同事版/家人版）

**问卷样例（朋友版）：**

```
关于 [用户名] 的人格反馈

你和他/她的关系：[朋友]
认识多久：[___]

1. 他/她不开心的时候，通常怎么表现？
   □ 直接说出来  □ 变沉默  □ 发脾气  □ 假装没事  □ 找人倾诉
   补充：___

2. 他/她拒绝别人的方式是？
   □ 直接说不  □ 找借口  □ 拖着不回复  □ 答应但不做  □ 看情况
   补充：___

3. 你觉得他/她最明显的优点是什么？（选最多3个）
   □ 靠谱  □ 有趣  □ 真诚  □ 聪明  □ 善良  □ 有主见  □ 包容
   补充：___

4. 你觉得他/她最大的盲点是什么？
   （自由回答）___

5. 你和他/她意见不一致的时候，他/她通常怎么处理？
   □ 据理力争  □ 表面同意  □ 沉默  □ 开玩笑化解  □ 直接翻脸
   补充：___

6. 你觉得他/她对自己的什么认知是不准确的？
   （自由回答）___

7. 有没有一个场景你觉得特别能代表他/她这个人？
   （自由回答）___
```

**他者数据格式：**

```json
{
  "id": "other_uuid",
  "timestamp": "ISO时间",
  "source": "other_perspective",
  "type": "external_feedback",
  "content": {
    "respondent_relation": "friend",
    "known_duration": "5年",
    "respondent_id": "匿名或代号",
    "answers": [
      {
        "question_id": "q1",
        "question": "他/她不开心的时候通常怎么表现？",
        "selected": ["变沉默", "假装没事"],
        "supplement": "他不会直接说，但你能感觉到气氛变了"
      }
    ]
  },
  "metadata": {
    "questionnaire_version": "friend_v1"
  }
}
```

**存储：** `data/others/{respondent_id}_{date}.json`

**Phase 2 升级方向：**
- 生成 Web 链接，对方在浏览器直接填写，数据自动回传
- 对方可以跟 AI 对话式地描述用户（比问卷更自然）

---

### 支柱四：对话训练 (Dialogue Training)

**目标：** 用户通过直接对话教 AI 自己是什么样的人。

**两种模式：**

**模式A：场景训练**
AI 给出场景，用户回应，AI 从回应中提取人格特征。

场景库按维度组织：

```
冲突处理:
  - "你最好的朋友背后说了你坏话，你怎么办？"
  - "工作上你知道同事在偷懒但老板不知道，你说不说？"

情感表达:
  - "一个很久没联系的朋友突然找你诉苦，你怎么回应？"
  - "你心情很差但朋友约你出去，你去不去？"

决策风格:
  - "有两个工作机会，一个稳定但无聊，一个风险高但有趣，你选哪个？为什么？"

社交边界:
  - "有个不太熟的人总约你，你怎么处理？"
  - "朋友圈有人发了你不认同的观点，你会评论吗？"

自我认知:
  - "你觉得你最大的缺点是什么？你试过改吗？"
  - "你最怕别人怎么评价你？"
```

**模式B：风格教学**
用户直接示范或纠正 AI 的输出。

```
用户: "如果有人问我周末干嘛了，我一般会说'没干嘛，在家躺着'，
       但其实我可能看了一天书。我不喜欢主动展示自己的爱好。"

→ AI 提取: 表达风格=低调/内敛，自我展示意愿=低，
           存在"表面随意但实际有内容"的模式
```

**对话训练输出格式：**

```json
{
  "id": "training_uuid",
  "timestamp": "ISO时间",
  "source": "dialogue_training",
  "type": "scenario_response | style_teaching | correction",
  "content": {
    "mode": "scenario",
    "scenario": "朋友背后说你坏话",
    "dimension": "conflict_handling",
    "user_response": "用户原话",
    "extracted_traits": {
      "conflict_style": "avoidant_then_direct",
      "detail": "先观察，确认事实后才直接找对方谈，不会公开撕"
    }
  }
}
```

**存储：** `data/training/{date}.jsonl`

---

## 连贯性框架

### 问题

AI 迭代快，模型会换，平台会换。今天用 Claude，明天可能用 GPT，后天可能用开源模型。人格数据不能被锁死在某个 AI 的上下文里。

### 解决方案：三层架构

```
┌─────────────────────────────────────────┐
│  第一层：原始数据层 (Raw Data)            │
│  所有原始输入，永久保留，格式固定          │
│  任何 AI 都能直接读取的 JSON/JSONL        │
│                                          │
│  data/prehistory/  ← 前史对话             │
│  data/diary/       ← 日记                │
│  data/others/      ← 他者反馈             │
│  data/training/    ← 对话训练             │
│  data/raw/         ← 被动采集（辅助）      │
└──────────────────┬──────────────────────┘
                   │ AI 处理（可随时用新模型重新生成）
                   ▼
┌─────────────────────────────────────────┐
│  第二层：人格模型层 (Persona Model)       │
│  AI 分析原始数据后生成的结构化人格描述     │
│  这层可以随 AI 升级而重新生成             │
│                                          │
│  persona/profile.json      ← 人格档案    │
│  persona/corrections.jsonl ← 宿主修正    │
│  persona/weekly_reports/   ← 周报告      │
└──────────────────┬──────────────────────┘
                   │ 导出
                   ▼
┌─────────────────────────────────────────┐
│  第三层：人格宪法层 (Constitution)        │
│  给任何 AI 使用的、自包含的提示文件        │
│  拿着这个文件去任何平台都能立即生效        │
│                                          │
│  export/constitution.md    ← 人格宪法    │
│  export/few_shots.jsonl    ← 对话范例    │
│  export/reading_guide.md   ← 数据读取指南 │
└─────────────────────────────────────────┘
```

### 关键：数据读取指南 (reading_guide.md)

这是连贯性的核心。它是一份写给 AI 的说明书：

```markdown
# MemorySave 数据读取指南

本文件告诉任何 AI 系统如何读取和理解本项目的人格数据。

## 数据目录结构
- data/prehistory/ — 前史访谈记录
- data/diary/ — 用户日记
- data/others/ — 他者反馈问卷
- data/training/ — 对话训练记录
- data/raw/ — 被动采集数据（辅助）
- persona/ — AI 生成的人格模型
- export/ — 可移植的人格导出包

## 每种数据的格式说明
[列出每种 JSON 的字段含义]

## 读取优先级
1. 先读 export/constitution.md（如果存在）— 最快了解人格
2. 再读 persona/profile.json — 结构化人格描述
3. 再读 persona/corrections.jsonl — 宿主修正（优先级最高）
4. 需要深入时读原始数据

## 人格表达规则
- corrections 中的修正永远覆盖 profile 中的分析
- 用户原话权重 > AI 分析结论
- 他者反馈用于交叉验证，不直接覆盖用户自述
- 但如果多个他者反馈一致且与用户自述矛盾，应标注这个冲突

## schema 版本
当前版本: v1
如字段含义发生变化，此文件会同步更新
```

### 人格宪法 (constitution.md) 格式

这是最终可移植产物，任何 AI 拿到就能用：

```markdown
# [用户名] 的人格宪法 v{版本号}

生成时间: {ISO时间}
基于数据: 前史{N}次, 日记{N}篇, 他者反馈{N}份, 训练对话{N}次

## 核心身份
[一段第一人称自我描述]

## 性格特质
[列表，每条附证据来源]

## 说话风格
[具体描述，含口头禅和范例]

## 价值排序
[什么比什么重要，附决策案例]

## 冲突模式
[怎么处理不同类型的冲突]

## 社交边界
[对不同亲密度的人的不同表达尺度]

## 情绪模式
[什么触发什么情绪，怎么表达，怎么恢复]

## 盲点（来自他者反馈）
[自己不一定承认但多人反馈一致的特征]

## 硬性规则
- 不许讨好式回答
- [其他用户自定义规则]

## 范例对话
[3-5段真实对话片段作为风格参考]
```

---

## 隐私等级系统

沿用之前讨论的自动分类方案，正式定义三个等级：

| 等级 | 定义 | AI 使用规则 |
|------|------|------------|
| public | 可以对任何人展示 | 自由引用 |
| private | 只在用户本人面前提及 | 仅在宿主独处时使用 |
| core | 存在但不主动提及 | 仅在用户主动问起时才涉及 |

每条记忆记录增加字段：`"privacy": "public | private | core"`

自动分类规则引擎配置：

```json
{
  "rules": [
    {"condition": "source == 'diary' && time.hour >= 23", "privacy": "private"},
    {"condition": "source == 'other_perspective'", "privacy": "private"},
    {"condition": "topic_discussed_with_count <= 2", "privacy": "private"},
    {"condition": "domain_in_blocklist", "privacy": "core"}
  ],
  "domain_blocklist": ["用户自行配置"],
  "default_privacy": "public"
}
```

---

## SKILL 清单

| SKILL 名 | 用途 | 优先级 |
|-----------|------|--------|
| /persona-prehistory | 前史心理侧写式引导访谈 | P0 |
| /persona-diary | 日记分析与周报告生成 | P0 |
| /persona-train | 场景训练与风格教学 | P0 |
| /persona-chat | 以宿主人格对话（带反讨好规则） | P0 |
| /persona-memory | 记忆查询与时间线 | P1 |
| /persona-export | 生成人格宪法与导出包 | P1 |
| /persona-status | 系统状态与统计 | P2 |

---

## MVP 范围

只做这些，其他都不做：

1. 前史引导对话（1个 SKILL + 存储）
2. 日记写入与自动分析（界面 + 存储）
3. 他者问卷生成与导入（问卷模板 + 导入工具）
4. 场景训练对话（1个 SKILL + 场景库）
5. 人格宪法导出（reading_guide.md + constitution.md）
6. 隐私等级自动标记

不做：被动采集自动化、MCP Server、Web 应用、云同步、多设备
