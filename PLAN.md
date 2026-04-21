# MemorySave - 个人记忆保留计划

## 项目愿景

通过持续记录个人行为与记忆数据，构建一个可以被 AI 读取并复现宿主人格的系统。
宿主可以不断修正 AI 人格，直至 AI 具备宿主真正人格的影子。

---

## 当前进度（已完成 / 待做）

### 已落盘的文件

以下文件已经生成，**但宿主尚未审阅确认**，可能需要修改：

- `core/models.py` — 数据模型（MemoryRecord、PersonaProfile 等）
- `core/storage.py` — JSONL 文件存储引擎
- `core/timeline.py` — 时间线查询
- `collector/wechat_collector.py` — 微信PC数据库采集器（基于 pywxdump）
- `collector/scheduler.py` — 定时采集调度器
- `collector/dedup.py` — 去重引擎
- `importer/cli.py` — 手动导入 CLI（读书/事件/想法/自由文本）
- `main.py` — CLI 主入口
- `config.yaml` — 全局配置
- `skills/persona.md` — /persona SKILL 初版
- `.claude/skills/persona.md` — SKILL 副本

**注意：这些代码是未经宿主确认就提前写的，仅供参考，宿主有权要求重写。**

### 待做事项（讨论已确认方向，尚未实现）

1. **情绪作为独立记忆类型** — 不只是标签，而是完整记录：时间、触发原因、情绪类型、强度、自述
2. **更广泛的数据源采集** — 浏览器历史、音乐/视频记录、社交媒体发布、照片、备忘录、屏幕使用时间
3. **隐私等级系统** — 三级（公开/私密/核心隐私）+ 自动分类规则
4. **人格层与记忆层分离** — 两个独立 SKILL 而非合一
5. **人格训练 SKILL** — 通过场景模拟提取宿主真实人格
6. **CLAUDE.md 人格宪法** — 底层人格硬规则
7. **MCP Server** — 本地记忆查询服务
8. **Few-shot 样本库** — 真实对话片段作为风格范例

---

## 核心设计决策（对话中确认）

### 隐私等级自动分类规则

宿主明确提出：不希望手动标记每条记忆的隐私等级，需要自动化。

**自动分类规则：**
- **基于来源**：浏览器无痕模式 → 私密；特定域名/app → 预设规则表自动归类
- **基于社交频率**：某话题只跟1-2个人聊过 → 私密；跟很多人聊 → 公开
- **基于时间场景**：深夜独处时的记录 → 倾向私密
- **基于关系亲密度**：联系人分级（只做一次），只和最亲密的人讨论过的话题 → 自动私密

用户只需一次初始配置，之后自动分类，偶尔手动修正。

### 人格层与记忆层分离

宿主指出 AI 有"附和人的冲动"，单纯读记忆不够，需要专门的人格交互规则。

**三个 SKILL 拆分：**
- `/persona-memory` — 记忆读取、时间线浏览、记忆统计
- `/persona-chat` — 人格表达，硬性约束 AI 交互方式（不许讨好、该怼就怼、保持宿主说话风格）
- `/persona-train` — 人格训练，预设场景让宿主回应，AI 从中提取人格特征

**人格交互层需要定义的维度：**
- 怼人的条件和方式
- 对不同意观点的表达方式（直说 vs 委婉）
- 说话节奏（长段 vs 短句）
- 幽默风格
- 话题切换习惯
- 回应夸奖的方式
- 社交边界感（对不同亲密度的人不同的表达尺度）

### 情绪记忆

宿主希望记录情绪本身作为独立记忆，不只是附属标签。

**情绪记忆应包含：**
- 时间
- 触发原因
- 情绪类型（沮丧/开心/焦虑/愤怒/平静...）
- 强度
- 宿主自述
- 持续时间（可选）

这样 AI 复刻人格时能理解宿主的情绪模式：什么让他开心、什么让他沮丧、他如何处理情绪。

### 除 SKILL 外的其他人格加载方式

- **CLAUDE.md 人格宪法**：写在项目根目录，每次对话自动加载，作为 AI "潜意识"级别的人格规则
- **MCP Server**：本地服务，AI 对话中可随时查询记忆库，不需要手动调 SKILL
- **Few-shot 样本库**：存一批宿主真实对话片段，AI 模仿时直接参考原话风格

## 架构概览

```
┌─────────────────────────────────────────────────┐
│                   宿主 (Host)                     │
│  修正人格 ←→ 审查记忆 ←→ 补充离线记忆              │
└──────────┬──────────────────────┬────────────────┘
           │                      │
           ▼                      ▼
┌──────────────────┐   ┌──────────────────┐
│   记忆采集器       │   │   手动导入器       │
│  (Collector)      │   │  (Importer)       │
│                   │   │                   │
│ • 微信DB自动解析    │   │ • 读书笔记导入     │
│ • 定时任务调度      │   │ • 线下经历记录     │
│ • 去重 & 时间戳    │   │ • 自由文本输入     │
└────────┬─────────┘   └────────┬──────────┘
         │                      │
         ▼                      ▼
┌─────────────────────────────────────────────────┐
│              统一记忆存储 (Memory Store)           │
│                                                   │
│  V1: JSON 文件 (按日期/来源组织)                    │
│  V2: SQLite → 云数据库                             │
│                                                   │
│  memories/                                        │
│  ├── raw/wechat/2024-01-15.jsonl                  │
│  ├── raw/manual/2024-01-15.jsonl                  │
│  ├── index/timeline.jsonl                         │
│  ├── persona/profile.json                         │
│  └── persona/corrections.jsonl                    │
└──────────────────────┬──────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────┐
│            AI 人格复刻 SKILL                      │
│           /persona 命令                           │
│                                                   │
│  • 读取记忆文件，分析人格特征                        │
│  • 以宿主身份进行对话                               │
│  • 接受宿主修正并持久化                             │
│  • 显示记忆时间线                                   │
└─────────────────────────────────────────────────┘
```

### 人格训练场景预设（/persona-train 用）

以下场景用于通过模拟对话提取宿主真实人格：

**社交场景**
- 朋友找你借钱
- 不太熟的人突然套近乎
- 有人在群里说了你不同意的观点
- 有人夸你
- 无聊的时候你会主动找谁聊什么

**冲突场景**
- 工作中别人甩锅给你
- 被误解了你怎么反应
- 你明确知道对方错了

**价值观场景**
- 对某个社会热点的看法
- 做一个有利弊权衡的决策
- 朋友做了你不认同的事

**情绪场景**
- 非常沮丧的时候你会做什么
- 开心的时候你怎么表达
- 焦虑时的行为模式

---

## 阶段规划

### Phase 1 — MVP (当前)
- Python CLI 工具
- JSON 文件存储
- 微信 PC 数据库自动解析 + 定时采集
- 手动导入离线记忆（含情绪记忆）
- Claude Code SKILL `/persona-memory`、`/persona-chat`、`/persona-train`
- 隐私等级自动分类规则引擎

### Phase 2 — 增强
- SQLite 存储 + 全文检索
- 更多数据源 (浏览器历史、音乐记录、社交媒体、照片等)
- CLAUDE.md 人格宪法
- Few-shot 样本库
- MCP Server 本地记忆查询
- 人格画像可视化

### Phase 3 — 产品化
- GUI 桌面应用 (Electron/Tauri)
- 云同步 & 多设备支持
- 独立 Web 人格对话应用

---

## 核心数据格式

### 记忆记录 (Memory Record)

每条记忆是一个 JSON 对象，所有来源使用统一格式：

```json
{
  "id": "uuid-v4",
  "timestamp": "2024-01-15T14:30:00+08:00",
  "collected_at": "2024-01-16T03:00:00+08:00",
  "source": "wechat | manual | book | browser | ...",
  "type": "conversation | thought | reading | event | reflection",
  "content": { },
  "metadata": {
    "participants": [],
    "context": "",
    "topics": [],
    "emotions": []
  },
  "tags": []
}
```

**关键规则：**
- `timestamp` = 事件发生的真实时间（从原始数据提取）
- `collected_at` = 系统采集/录入的时间
- `id` = 全局唯一，用于去重
- 微信消息的 `id` 格式为 `wx_{msg_svr_id}`，天然去重

### 微信对话记录格式

```json
{
  "id": "wx_123456789",
  "timestamp": "2024-01-15T14:30:00+08:00",
  "collected_at": "2024-01-16T03:00:00+08:00",
  "source": "wechat",
  "type": "conversation",
  "content": {
    "chat_type": "private | group",
    "chat_name": "张三",
    "chat_id": "wxid_xxx",
    "direction": "sent | received",
    "sender_name": "我",
    "msg_type": "text | image | voice | video | link | file",
    "text": "消息的文字内容",
    "media_path": null
  },
  "metadata": {
    "participants": ["我", "张三"],
    "context": "private_chat"
  },
  "tags": []
}
```

### 手动导入记录格式

```json
{
  "id": "manual_uuid",
  "timestamp": "2024-01-10T00:00:00+08:00",
  "collected_at": "2024-01-16T10:00:00+08:00",
  "source": "book",
  "type": "reading",
  "content": {
    "title": "书名",
    "author": "作者",
    "chapter": "章节（可选）",
    "notes": "读书笔记或感想",
    "quotes": ["摘录的句子"],
    "rating": 8
  },
  "metadata": {
    "topics": ["哲学", "认知科学"],
    "emotions": ["受启发"]
  },
  "tags": ["reading", "philosophy"]
}
```

### 人格档案格式

```json
{
  "version": 1,
  "updated_at": "2024-01-16T10:00:00+08:00",
  "identity": {
    "name": "",
    "self_description": ""
  },
  "personality": {
    "traits": [],
    "values": [],
    "communication_style": "",
    "humor_style": "",
    "thinking_patterns": []
  },
  "preferences": {
    "topics_of_interest": [],
    "dislikes": [],
    "habits": []
  },
  "relationships": {},
  "knowledge_domains": [],
  "catchphrases": [],
  "worldview": ""
}
```

### 宿主修正记录

```json
{
  "id": "corr_uuid",
  "timestamp": "2024-01-16T10:30:00+08:00",
  "field": "personality.communication_style",
  "old_value": "正式、书面化",
  "new_value": "随意、口语化、偶尔用梗",
  "reason": "我说话没那么正式，日常很随意的"
}
```

---

## 目录结构

```
MemorySaveProject/
├── PLAN.md                          # 本文件
├── README.md
├── requirements.txt
├── config.yaml                      # 全局配置
│
├── collector/                       # 记忆采集器
│   ├── __init__.py
│   ├── wechat_collector.py          # 微信DB解析 & 采集
│   ├── scheduler.py                 # 定时任务调度
│   └── dedup.py                     # 去重引擎
│
├── importer/                        # 手动导入器
│   ├── __init__.py
│   ├── cli.py                       # CLI 交互界面
│   ├── book_importer.py             # 读书笔记导入
│   └── event_importer.py            # 线下事件导入
│
├── core/                            # 核心模块
│   ├── __init__.py
│   ├── models.py                    # 数据模型定义
│   ├── storage.py                   # 存储引擎 (V1: 文件)
│   └── timeline.py                  # 时间线管理
│
├── data/                            # 记忆数据 (gitignore)
│   ├── raw/
│   │   ├── wechat/
│   │   └── manual/
│   ├── index/
│   ├── persona/
│   │   ├── profile.json
│   │   └── corrections.jsonl
│   └── state/
│       └── collector_state.json     # 采集器状态(上次采集位置)
│
├── skills/                          # Claude Code SKILL
│   └── persona.md                   # /persona skill 定义
│
└── main.py                          # 主入口
```

---

## 模块详细设计

### 1. 微信采集器 (collector/wechat_collector.py)

**依赖**: pywxdump (微信数据库解密工具)

**工作流程**:
1. 定位微信 PC 端数据库文件
2. 获取解密密钥
3. 解密并读取消息表
4. 按 `collector_state.json` 中记录的上次采集位置，仅提取新消息
5. 转换为统一记忆格式
6. 去重后写入 `data/raw/wechat/{date}.jsonl`
7. 更新采集状态

**定时调度**:
- 使用 `schedule` 库或 Windows Task Scheduler
- 支持配置采集时间（如每天 03:00）
- 采集前检查微信是否在运行

### 2. 手动导入器 (importer/cli.py)

**交互式CLI**:
```
$ python main.py import
> 选择类型: [1]读书 [2]事件 [3]想法 [4]自由文本
> 1
> 书名: 思考，快与慢
> 作者: 丹尼尔·卡尼曼
> 阅读时间段: 2024-01-01 ~ 2024-01-10
> 笔记/感想: 系统1和系统2的概念很有启发...
> 标签(逗号分隔): 心理学, 认知科学
✓ 已保存记忆: manual_a1b2c3d4
```

### 3. 存储引擎 (core/storage.py)

**V1 文件存储**:
- 每天一个 `.jsonl` 文件（每行一条记录）
- 按来源分目录：`data/raw/{source}/{date}.jsonl`
- 索引文件：`data/index/timeline.jsonl`（按时间排序的记录引用）

### 4. Claude Code SKILL — /persona

**功能**:
- `/persona chat` — 以宿主人格进行对话
- `/persona analyze` — 分析现有记忆，生成/更新人格档案
- `/persona correct` — 宿主修正人格描述
- `/persona timeline [日期范围]` — 查看记忆时间线
- `/persona status` — 查看记忆统计

---

## 配置文件 (config.yaml)

```yaml
# MemorySave 配置
host:
  name: ""
  timezone: "Asia/Shanghai"

collector:
  wechat:
    enabled: true
    schedule: "03:00"          # 每天凌晨3点自动采集
    db_path: ""                # 留空则自动检测
    decrypt_key: ""            # 留空则自动获取
    include_groups: true       # 是否包含群聊
    exclude_chats: []          # 排除的聊天 (wxid)

storage:
  type: "file"                 # file | sqlite (V2)
  data_dir: "./data"

persona:
  auto_analyze: true           # 采集后自动更新人格分析
  memory_window: 1000          # 人格分析时读取的最近记录数
```
