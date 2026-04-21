# MemorySave 使用教程

这是一个本地个人记忆保留工具。当前版本已经有：

- CLI 命令行入口
- JSONL 文件存储
- 手动导入读书、事件、想法、自由文本
- 时间线浏览和统计
- 基础桌面 GUI
- 微信采集器代码骨架

当前还没完成的部分：

- 情绪作为独立记忆类型
- 隐私分级自动分类
- `/persona-memory`、`/persona-chat`、`/persona-train` 三拆分
- 完整人格分析与训练链路

## 1. 环境准备

建议环境：

- Windows
- Python 3.9 及以上

安装依赖：

```powershell
py -3 -m pip install -r requirements.txt
```

如果你只想先用基础统计、时间线和 GUI，最少也需要装：

```powershell
py -3 -m pip install pyyaml schedule
```

如果你要采集微信记录，再额外安装：

```powershell
py -3 -m pip install pywxdump
```

普通用户更推荐直接双击：

- `install_wechat_import.bat`

## 2. 项目结构

主要目录：

- `main.py`：CLI 主入口
- `gui.py`：桌面图形界面
- `config.yaml`：配置文件
- `data/raw/`：原始记忆数据
- `data/index/timeline.jsonl`：时间线索引
- `data/persona/`：人格档案和修正记录
- `collector/`：采集器
- `importer/`：手动导入逻辑
- `core/`：存储、模型、时间线

## 3. 命令行怎么用

查看帮助：

```powershell
py -3 main.py help
```

当前可用命令：

- `collect`：立即跑一次微信采集
- `schedule`：启动定时采集
- `import`：交互式手动导入
- `timeline [N]`：查看最近 N 条时间线
- `stats`：查看统计
- `gui`：启动桌面 GUI

### 3.1 手动导入

启动：

```powershell
py -3 main.py import
```

你会看到 4 种导入类型：

- 读书笔记
- 线下事件/经历
- 想法/反思
- 自由文本

时间格式支持：

- `2026-04-18`
- `2026-04-18 21:30`
- `2026/04/18`
- `2026-04-01~2026-04-10`

### 3.2 查看时间线

查看最近 50 条：

```powershell
py -3 main.py timeline
```

查看最近 20 条：

```powershell
py -3 main.py timeline 20
```

### 3.3 查看统计

```powershell
py -3 main.py stats
```

输出包括：

- 总记录数
- 时间范围
- 各来源记录数
- 各来源覆盖天数

### 3.4 微信采集

立即采集一次：

```powershell
py -3 main.py collect
```

启动定时调度：

```powershell
py -3 main.py schedule
```

说明：

- 微信采集依赖 `pywxdump`
- 默认会尝试自动读取微信 PC 客户端信息
- 如果自动检测失败，可以在 `config.yaml` 里手动配置数据库路径和密钥

## 4. GUI 怎么用

启动 GUI：

```powershell
py -3 main.py gui
```

也可以直接：

```powershell
py -3 gui.py
```

GUI 目前有 3 个页签：

- `概览`
- `时间线`
- `微信导入`
- `手动导入`

### 4.1 概览页

你可以看到：

- 总记录数
- 时间范围
- 来源数
- 按来源的统计表

点击“刷新统计”可以重新读取本地数据。

### 4.2 时间线页

你可以：

- 输入要显示的最近条数
- 点击“刷新时间线”
- 查看格式化后的记忆时间线

### 4.3 手动导入页

GUI 支持 4 种记录：

- 读书
- 事件
- 想法
- 自由文本

每种记录都可以直接填写表单并保存。保存后会自动刷新：

- 概览统计
- 时间线

### 4.4 微信导入页

微信导入页支持三种操作：

- `安装自动导入组件`
- `运行导入诊断`
- `自动导入`
- `从路径导入`

推荐顺序：

1. 先双击 `install_wechat_import.bat`
2. 如果自动导入报错，双击 `diagnose_wechat_import.bat`
3. 打开 GUI，进入 `微信导入`
4. 先试 `自动导入`
5. 如果自动导入不可用，再选数据库文件或目录，点 `从路径导入`

## 5. 数据保存在哪里

默认保存在项目目录下的 `data/`。

典型结构：

```text
data/
├── raw/
│   ├── manual/
│   ├── thought/
│   ├── book/
│   └── wechat/
├── index/
│   └── timeline.jsonl
├── persona/
└── state/
```

说明：

- 每天一个 `jsonl` 文件
- 每行一条记录
- `timestamp` 是事件发生时间
- `collected_at` 是采集或录入时间

## 6. 配置文件怎么改

配置文件基于 `config.example.yaml` 创建本地 `config.yaml`。

示例项：

```yaml
host:
  name: ""
  timezone: "Asia/Shanghai"

collector:
  wechat:
    enabled: true
    schedule: "03:00"
    db_path: ""
    decrypt_key: ""
    include_groups: true
    exclude_chats: []

storage:
  type: "file"
  data_dir: "./data"
```

最常改的是：

- `collector.wechat.schedule`
- `collector.wechat.db_path`
- `collector.wechat.decrypt_key`
- `storage.data_dir`

## 7. 一个最短上手流程

第一次使用建议这样走：

1. 安装依赖
2. 启动 GUI
3. 先手动录入几条读书、事件、想法
4. 去“概览”看统计是否增长
5. 去“时间线”看展示效果
6. 确认数据目录里已经生成 `jsonl` 文件

对应命令：

```powershell
py -3 -m pip install -r requirements.txt
py -3 main.py gui
```

## 8. 当前限制

你现在需要知道的限制：

- GUI 还没有接微信采集按钮
- GUI 还没有人格分析和人格聊天
- 还没有情绪记忆专用表单
- 还没有隐私等级字段和自动分类
- 还没有 SQLite 和全文检索

所以目前最适合的用法是：

- 用 GUI 或 CLI 先积累记忆数据
- 用 CLI 跑微信采集
- 后续再把人格层接上

## 9. 常见问题

### 9.1 `No module named yaml`

说明没安装依赖。执行：

```powershell
py -3 -m pip install -r requirements.txt
```

### 9.2 GUI 打不开

先确认你在 Windows 自带 Python 环境里有 `tkinter`。

可以测试：

```powershell
py -3 -m tkinter
```

如果能弹出一个测试窗口，说明 GUI 环境正常。

### 9.3 微信采集失败

先排查：

- 微信 PC 是否正在登录
- `pywxdump` 是否安装
- `config.yaml` 是否配置了数据库路径或解密信息

## 10. 下一步建议

如果你要继续往下做，推荐顺序是：

1. 补“情绪记忆”数据模型和 GUI 表单
2. 补“隐私等级”字段和自动分类
3. 把 `persona` 拆成三个独立 skill
4. 做人格分析和人格修正持久化
