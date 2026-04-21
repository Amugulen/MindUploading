"""MemorySave desktop GUI."""

from __future__ import annotations

import os
import json
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, messagebox, scrolledtext, ttk

from collector.wechat_collector import WeChatCollector
from core.models import (
    BookContent,
    CST,
    EventContent,
    MemoryRecord,
    MemorySource,
    MemoryType,
    ThoughtContent,
)
from core.storage import MemoryStorage
from core.timeline import Timeline
from core.prehistory import (
    TOPICS,
    PrehistoryAnalyzer,
    PrehistoryCorrection,
    PrehistoryMessage,
    PrehistoryProfileBuilder,
    PrehistoryStore,
    generate_correction_id,
    make_prehistory_followup,
)


def load_config() -> dict:
    config_path = Path(__file__).parent / "config.yaml"
    if not config_path.exists():
        return {}

    try:
        import yaml
    except ModuleNotFoundError:
        return {}

    with open(config_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def parse_time_input(time_str: str) -> str:
    if not time_str:
        return MemoryRecord.now_iso()

    value = time_str.strip()
    if "~" in value:
        value = value.split("~", 1)[0].strip()

    formats = [
        "%Y-%m-%d %H:%M",
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d",
        "%Y/%m/%d %H:%M",
        "%Y/%m/%d",
    ]

    for fmt in formats:
        try:
            dt = datetime.strptime(value, fmt)
            return dt.replace(tzinfo=CST).isoformat()
        except ValueError:
            continue

    raise ValueError(f"无法解析时间格式: {time_str}")


def parse_tags(raw: str) -> list[str]:
    return [item.strip() for item in raw.split(",") if item.strip()]


class MemorySaveGUI:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("MemorySave")
        self.root.geometry("1100x760")
        self.root.minsize(980, 680)

        config = load_config()
        data_dir = config.get("storage", {}).get("data_dir", "./data")
        self.storage = MemoryStorage(data_dir)
        self.timeline = Timeline(self.storage)
        self.prehistory_store = PrehistoryStore(data_dir)
        self.prehistory_analyzer = PrehistoryAnalyzer()
        self.prehistory_session_id = ""
        self.prehistory_topic = ""
        self.prehistory_questions: list[str] = []
        self.prehistory_question_index = 0
        self.prehistory_last_question = ""
        self.prehistory_waiting_for_followup = False
        self.prehistory_finished = False
        self.prehistory_last_draft: dict | None = None
        self.prehistory_correction_targets: list[dict] = []

        self._configure_style()
        self._build_layout()
        self.refresh_dashboard()
        self.refresh_timeline()

    def _configure_style(self):
        self.root.configure(bg="#f4efe7")
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TFrame", background="#f4efe7")
        style.configure("Card.TFrame", background="#fffaf2", relief="flat")
        style.configure("TLabel", background="#f4efe7", foreground="#2a2622", font=("Microsoft YaHei UI", 10))
        style.configure("Title.TLabel", font=("Microsoft YaHei UI", 18, "bold"), background="#f4efe7")
        style.configure("Muted.TLabel", foreground="#6c655d", background="#f4efe7")
        style.configure("TButton", font=("Microsoft YaHei UI", 10), padding=8)
        style.configure("Accent.TButton", font=("Microsoft YaHei UI", 10, "bold"))
        style.map("Accent.TButton", background=[("active", "#b95c38"), ("!disabled", "#d16a43")], foreground=[("!disabled", "white")])
        style.configure("TNotebook", background="#f4efe7", borderwidth=0)
        style.configure("TNotebook.Tab", font=("Microsoft YaHei UI", 10, "bold"), padding=(14, 8))
        style.configure("Treeview", rowheight=28, font=("Consolas", 10))
        style.configure("Treeview.Heading", font=("Microsoft YaHei UI", 10, "bold"))

    def _build_layout(self):
        container = ttk.Frame(self.root, padding=18)
        container.pack(fill="both", expand=True)

        header = ttk.Frame(container)
        header.pack(fill="x", pady=(0, 14))

        ttk.Label(header, text="MemorySave", style="Title.TLabel").pack(anchor="w")
        ttk.Label(
            header,
            text="桌面版覆盖前史访谈、手动录入、统计、时间线浏览和微信导入。",
            style="Muted.TLabel",
        ).pack(anchor="w", pady=(4, 0))

        notebook = ttk.Notebook(container)
        notebook.pack(fill="both", expand=True)

        self.dashboard_tab = ttk.Frame(notebook, padding=12)
        self.prehistory_tab = ttk.Frame(notebook, padding=12)
        self.timeline_tab = ttk.Frame(notebook, padding=12)
        self.wechat_tab = ttk.Frame(notebook, padding=12)
        self.import_tab = ttk.Frame(notebook, padding=12)

        notebook.add(self.dashboard_tab, text="概览")
        notebook.add(self.prehistory_tab, text="前史访谈")
        notebook.add(self.timeline_tab, text="时间线")
        notebook.add(self.wechat_tab, text="微信导入")
        notebook.add(self.import_tab, text="手动导入")

        self._build_dashboard_tab()
        self._build_prehistory_tab()
        self._build_timeline_tab()
        self._build_wechat_tab()
        self._build_import_tab()

    def _build_dashboard_tab(self):
        top_bar = ttk.Frame(self.dashboard_tab)
        top_bar.pack(fill="x", pady=(0, 12))

        ttk.Button(top_bar, text="刷新统计", style="Accent.TButton", command=self.refresh_dashboard).pack(side="left")

        cards = ttk.Frame(self.dashboard_tab)
        cards.pack(fill="x", pady=(0, 12))

        self.total_var = tk.StringVar(value="0")
        self.range_var = tk.StringVar(value="暂无数据")
        self.sources_var = tk.StringVar(value="0")

        for title, variable in (
            ("总记录数", self.total_var),
            ("时间范围", self.range_var),
            ("来源数", self.sources_var),
        ):
            card = ttk.Frame(cards, style="Card.TFrame", padding=16)
            card.pack(side="left", fill="both", expand=True, padx=(0, 10))
            ttk.Label(card, text=title, style="Muted.TLabel").pack(anchor="w")
            ttk.Label(card, textvariable=variable, font=("Microsoft YaHei UI", 16, "bold")).pack(anchor="w", pady=(8, 0))

        table_frame = ttk.Frame(self.dashboard_tab)
        table_frame.pack(fill="both", expand=True)

        ttk.Label(table_frame, text="按来源统计").pack(anchor="w", pady=(0, 6))
        self.stats_tree = ttk.Treeview(table_frame, columns=("source", "count", "days"), show="headings", height=10)
        self.stats_tree.heading("source", text="来源")
        self.stats_tree.heading("count", text="记录数")
        self.stats_tree.heading("days", text="覆盖天数")
        self.stats_tree.column("source", width=160, anchor="w")
        self.stats_tree.column("count", width=120, anchor="center")
        self.stats_tree.column("days", width=120, anchor="center")
        self.stats_tree.pack(fill="both", expand=True)

    def _build_timeline_tab(self):
        controls = ttk.Frame(self.timeline_tab)
        controls.pack(fill="x", pady=(0, 10))

        ttk.Label(controls, text="最近条数").pack(side="left")
        self.timeline_limit_var = tk.StringVar(value="50")
        ttk.Entry(controls, textvariable=self.timeline_limit_var, width=10).pack(side="left", padx=(8, 12))
        ttk.Button(controls, text="刷新时间线", style="Accent.TButton", command=self.refresh_timeline).pack(side="left")

        self.timeline_text = scrolledtext.ScrolledText(
            self.timeline_tab,
            wrap="word",
            font=("Consolas", 10),
            background="#fffaf2",
            foreground="#2a2622",
        )
        self.timeline_text.pack(fill="both", expand=True)

    def _build_prehistory_tab(self):
        intro = ttk.Frame(self.prehistory_tab)
        intro.pack(fill="x", pady=(0, 12))
        ttk.Label(
            intro,
            text="先做前史建模：选主题，像聊天一样回答，系统会保存原始访谈并生成证据化草稿。",
            style="Muted.TLabel",
        ).pack(anchor="w")
        ttk.Label(
            intro,
            text="如果旧草稿不准，可以直接重分析已有记录，不需要重新访谈。",
            style="Muted.TLabel",
        ).pack(anchor="w", pady=(4, 0))

        body = ttk.Panedwindow(self.prehistory_tab, orient="horizontal")
        body.pack(fill="both", expand=True)

        left = ttk.Frame(body, padding=8, style="Card.TFrame")
        right = ttk.Frame(body, padding=8)
        body.add(left, weight=1)
        body.add(right, weight=3)

        ttk.Label(left, text="访谈控制", font=("Microsoft YaHei UI", 11, "bold")).pack(anchor="w", pady=(0, 8))

        topic_row = ttk.Frame(left)
        topic_row.pack(fill="x", pady=(0, 8))
        ttk.Label(topic_row, text="主题", width=8).pack(side="left")
        self.prehistory_topic_var = tk.StringVar()
        topic_labels = [info["label"] for info in TOPICS.values()]
        self.prehistory_topic_combo = ttk.Combobox(
            topic_row,
            textvariable=self.prehistory_topic_var,
            values=topic_labels,
            state="readonly",
        )
        if topic_labels:
            self.prehistory_topic_combo.current(0)
        self.prehistory_topic_combo.pack(side="left", fill="x", expand=True)

        action_row = ttk.Frame(left)
        action_row.pack(fill="x", pady=(0, 10))
        ttk.Button(action_row, text="开始新访谈", style="Accent.TButton", command=self.start_prehistory_session).pack(fill="x")

        self.prehistory_session_var = tk.StringVar(value="当前会话: 未开始")
        ttk.Label(left, textvariable=self.prehistory_session_var, style="Muted.TLabel").pack(anchor="w", pady=(0, 12))

        list_header = ttk.Frame(left)
        list_header.pack(fill="x", pady=(0, 6))
        ttk.Label(list_header, text="已有访谈", font=("Microsoft YaHei UI", 10, "bold")).pack(side="left")
        ttk.Button(list_header, text="刷新", command=self.refresh_prehistory_sessions).pack(side="right")

        self.prehistory_session_list = tk.Listbox(left, height=10, exportselection=False, font=("Consolas", 9))
        self.prehistory_session_list.pack(fill="both", expand=True, pady=(0, 8))

        session_actions = ttk.Frame(left)
        session_actions.pack(fill="x", pady=(0, 12))
        ttk.Button(session_actions, text="加载记录", command=self.load_selected_prehistory_session).pack(fill="x", pady=(0, 6))
        ttk.Button(session_actions, text="重新分析", command=self.reanalyze_selected_prehistory_session).pack(fill="x", pady=(0, 6))
        ttk.Button(session_actions, text="生成前史底稿", command=self.build_prehistory_profile).pack(fill="x")

        ttk.Label(left, text="前史日志", font=("Microsoft YaHei UI", 10, "bold")).pack(anchor="w", pady=(8, 6))
        self.prehistory_log_text = scrolledtext.ScrolledText(
            left,
            wrap="word",
            font=("Consolas", 9),
            background="#fffaf2",
            foreground="#2a2622",
            height=12,
        )
        self.prehistory_log_text.pack(fill="both", expand=True)

        right_top = ttk.Frame(right)
        right_top.pack(fill="both", expand=True)

        qa_card = ttk.Frame(right_top, style="Card.TFrame", padding=12)
        qa_card.pack(fill="both", expand=True, pady=(0, 10))
        ttk.Label(qa_card, text="访谈对话", font=("Microsoft YaHei UI", 11, "bold")).pack(anchor="w")
        self.prehistory_chat_text = scrolledtext.ScrolledText(
            qa_card,
            wrap="word",
            font=("Microsoft YaHei UI", 10),
            background="#fffaf2",
            foreground="#2a2622",
            height=16,
        )
        self.prehistory_chat_text.pack(fill="both", expand=True, pady=(8, 10))

        input_row = ttk.Frame(qa_card)
        input_row.pack(fill="x")
        self.prehistory_answer_var = tk.StringVar()
        answer_entry = ttk.Entry(input_row, textvariable=self.prehistory_answer_var)
        answer_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))
        answer_entry.bind("<Return>", lambda event: self.submit_prehistory_answer())
        ttk.Button(input_row, text="提交回答", style="Accent.TButton", command=self.submit_prehistory_answer).pack(side="left", padx=(0, 8))
        ttk.Button(input_row, text="跳过", command=self.skip_prehistory_question).pack(side="left", padx=(0, 8))
        ttk.Button(input_row, text="结束并生成草稿", command=self.finish_prehistory_session).pack(side="left")

        draft_card = ttk.Frame(right, style="Card.TFrame", padding=12)
        draft_card.pack(fill="both", expand=True)
        ttk.Label(draft_card, text="侧写草稿", font=("Microsoft YaHei UI", 11, "bold")).pack(anchor="w")
        self.prehistory_draft_text = scrolledtext.ScrolledText(
            draft_card,
            wrap="word",
            font=("Consolas", 9),
            background="#fffaf2",
            foreground="#2a2622",
            height=16,
        )
        self.prehistory_draft_text.pack(fill="both", expand=True, pady=(8, 0))

        correction_card = ttk.Frame(right, style="Card.TFrame", padding=12)
        correction_card.pack(fill="both", expand=True, pady=(10, 0))
        ttk.Label(correction_card, text="纠偏", font=("Microsoft YaHei UI", 11, "bold")).pack(anchor="w")
        ttk.Label(
            correction_card,
            text="选中一条当前草稿结论，填写你认为更准确的说法。纠偏会写入 corrections.jsonl，并在重建前史底稿时生效。",
            style="Muted.TLabel",
        ).pack(anchor="w", pady=(4, 8))

        correction_split = ttk.Frame(correction_card)
        correction_split.pack(fill="both", expand=True)

        correction_left = ttk.Frame(correction_split)
        correction_left.pack(side="left", fill="both", expand=True, padx=(0, 10))
        correction_right = ttk.Frame(correction_split)
        correction_right.pack(side="left", fill="both", expand=True)

        ttk.Label(correction_left, text="可纠偏结论").pack(anchor="w", pady=(0, 6))
        self.prehistory_correction_tree = ttk.Treeview(
            correction_left,
            columns=("type", "claim", "confidence"),
            show="headings",
            height=10,
        )
        self.prehistory_correction_tree.heading("type", text="类型")
        self.prehistory_correction_tree.heading("claim", text="结论")
        self.prehistory_correction_tree.heading("confidence", text="置信度")
        self.prehistory_correction_tree.column("type", width=72, anchor="center")
        self.prehistory_correction_tree.column("claim", width=320, anchor="w")
        self.prehistory_correction_tree.column("confidence", width=82, anchor="center")
        self.prehistory_correction_tree.pack(fill="both", expand=True)
        self.prehistory_correction_tree.bind("<<TreeviewSelect>>", lambda event: self.populate_prehistory_correction_form())

        ttk.Label(correction_right, text="原结论").pack(anchor="w")
        self.prehistory_correction_old_var = tk.StringVar()
        ttk.Entry(correction_right, textvariable=self.prehistory_correction_old_var, state="readonly").pack(fill="x", pady=(4, 8))

        ttk.Label(correction_right, text="证据").pack(anchor="w")
        self.prehistory_correction_evidence_text = scrolledtext.ScrolledText(
            correction_right,
            wrap="word",
            height=5,
            font=("Microsoft YaHei UI", 9),
            background="#fffaf2",
            foreground="#2a2622",
        )
        self.prehistory_correction_evidence_text.pack(fill="both", expand=True, pady=(4, 8))
        self.prehistory_correction_evidence_text.configure(state="disabled")

        ttk.Label(correction_right, text="更准确的说法").pack(anchor="w")
        self.prehistory_correction_new_var = tk.StringVar()
        ttk.Entry(correction_right, textvariable=self.prehistory_correction_new_var).pack(fill="x", pady=(4, 8))

        ttk.Label(correction_right, text="原因").pack(anchor="w")
        self.prehistory_correction_reason_var = tk.StringVar(value="用户纠偏")
        ttk.Entry(correction_right, textvariable=self.prehistory_correction_reason_var).pack(fill="x", pady=(4, 8))

        correction_actions = ttk.Frame(correction_right)
        correction_actions.pack(fill="x", pady=(4, 0))
        ttk.Button(correction_actions, text="保存纠偏", style="Accent.TButton", command=self.save_prehistory_correction).pack(side="left", padx=(0, 8))
        ttk.Button(correction_actions, text="刷新纠偏列表", command=self.refresh_prehistory_correction_targets).pack(side="left")

        self.refresh_prehistory_sessions()
        self._append_prehistory_log("准备就绪。先选主题，再点“开始新访谈”。")

    def _build_import_tab(self):
        import_notebook = ttk.Notebook(self.import_tab)
        import_notebook.pack(fill="both", expand=True)

        self.book_tab = ttk.Frame(import_notebook, padding=12)
        self.event_tab = ttk.Frame(import_notebook, padding=12)
        self.thought_tab = ttk.Frame(import_notebook, padding=12)
        self.free_tab = ttk.Frame(import_notebook, padding=12)

        import_notebook.add(self.book_tab, text="读书")
        import_notebook.add(self.event_tab, text="事件")
        import_notebook.add(self.thought_tab, text="想法")
        import_notebook.add(self.free_tab, text="自由文本")

        self._build_book_form()
        self._build_event_form()
        self._build_thought_form()
        self._build_free_form()

    def _build_wechat_tab(self):
        intro = ttk.Frame(self.wechat_tab)
        intro.pack(fill="x", pady=(0, 12))
        ttk.Label(
            intro,
            text="支持两种方式：1）自动读取当前登录微信；2）选择已解密数据库文件或其所在目录。",
            style="Muted.TLabel",
        ).pack(anchor="w")
        ttk.Label(
            intro,
            text="如果自动导入不可用，先点“安装自动导入组件”，或者直接走“从路径导入”。",
            style="Muted.TLabel",
        ).pack(anchor="w", pady=(4, 0))

        options = ttk.Frame(self.wechat_tab, style="Card.TFrame", padding=16)
        options.pack(fill="x", pady=(0, 12))

        self.wechat_path_var = tk.StringVar()
        self.wechat_include_groups_var = tk.BooleanVar(value=True)
        self.wechat_exclude_var = tk.StringVar()

        path_row = ttk.Frame(options)
        path_row.pack(fill="x", pady=(0, 10))
        ttk.Label(path_row, text="数据库路径", width=14).pack(side="left")
        ttk.Entry(path_row, textvariable=self.wechat_path_var).pack(side="left", fill="x", expand=True, padx=(0, 10))
        ttk.Button(path_row, text="选文件", command=self.choose_wechat_file).pack(side="left", padx=(0, 6))
        ttk.Button(path_row, text="选目录", command=self.choose_wechat_directory).pack(side="left")

        flag_row = ttk.Frame(options)
        flag_row.pack(fill="x", pady=(0, 10))
        ttk.Checkbutton(flag_row, text="包含群聊", variable=self.wechat_include_groups_var).pack(side="left")

        exclude_row = ttk.Frame(options)
        exclude_row.pack(fill="x")
        ttk.Label(exclude_row, text="排除聊天 wxid", width=14).pack(side="left")
        ttk.Entry(exclude_row, textvariable=self.wechat_exclude_var).pack(side="left", fill="x", expand=True)

        actions = ttk.Frame(self.wechat_tab)
        actions.pack(fill="x", pady=(0, 12))
        ttk.Button(actions, text="安装自动导入组件", command=self.install_wechat_support).pack(side="left", padx=(0, 8))
        ttk.Button(actions, text="运行导入诊断", command=self.run_wechat_diagnosis).pack(side="left", padx=(0, 8))
        ttk.Button(actions, text="自动导入", style="Accent.TButton", command=self.import_wechat_auto).pack(side="left", padx=(0, 8))
        ttk.Button(actions, text="从路径导入", command=self.import_wechat_from_path).pack(side="left")

        log_frame = ttk.Frame(self.wechat_tab)
        log_frame.pack(fill="both", expand=True)
        ttk.Label(log_frame, text="导入日志").pack(anchor="w", pady=(0, 6))
        self.wechat_log_text = scrolledtext.ScrolledText(
            log_frame,
            wrap="word",
            font=("Consolas", 10),
            background="#fffaf2",
            foreground="#2a2622",
            height=16,
        )
        self.wechat_log_text.pack(fill="both", expand=True)
        self._append_wechat_log("准备就绪。自动导入需要先安装微信自动导入组件。")
        self._append_wechat_log("如果不想安装组件，也可以直接选择已解密的数据库文件或目录。")

    def _add_labeled_entry(self, parent: ttk.Frame, label: str, width: int = 40) -> tk.StringVar:
        row = ttk.Frame(parent)
        row.pack(fill="x", pady=6)
        ttk.Label(row, text=label, width=14).pack(side="left")
        variable = tk.StringVar()
        ttk.Entry(row, textvariable=variable, width=width).pack(side="left", fill="x", expand=True)
        return variable

    def _add_labeled_text(self, parent: ttk.Frame, label: str, height: int = 6) -> scrolledtext.ScrolledText:
        frame = ttk.Frame(parent)
        frame.pack(fill="both", expand=True, pady=6)
        ttk.Label(frame, text=label).pack(anchor="w")
        widget = scrolledtext.ScrolledText(
            frame,
            wrap="word",
            height=height,
            font=("Microsoft YaHei UI", 10),
            background="#fffaf2",
            foreground="#2a2622",
        )
        widget.pack(fill="both", expand=True, pady=(6, 0))
        return widget

    def _build_book_form(self):
        self.book_title_var = self._add_labeled_entry(self.book_tab, "书名")
        self.book_author_var = self._add_labeled_entry(self.book_tab, "作者")
        self.book_chapter_var = self._add_labeled_entry(self.book_tab, "章节")
        self.book_time_var = self._add_labeled_entry(self.book_tab, "阅读时间")
        self.book_rating_var = self._add_labeled_entry(self.book_tab, "评分 1-10")
        self.book_tags_var = self._add_labeled_entry(self.book_tab, "标签")
        self.book_quotes_var = self._add_labeled_entry(self.book_tab, "摘录 | 分隔")
        self.book_notes_text = self._add_labeled_text(self.book_tab, "笔记 / 感想")
        ttk.Button(self.book_tab, text="保存读书记录", style="Accent.TButton", command=self.save_book).pack(anchor="e", pady=(8, 0))

    def _build_event_form(self):
        self.event_title_var = self._add_labeled_entry(self.event_tab, "事件标题")
        self.event_location_var = self._add_labeled_entry(self.event_tab, "地点")
        self.event_people_var = self._add_labeled_entry(self.event_tab, "相关人物")
        self.event_time_var = self._add_labeled_entry(self.event_tab, "发生时间")
        self.event_tags_var = self._add_labeled_entry(self.event_tab, "标签")
        self.event_desc_text = self._add_labeled_text(self.event_tab, "事件描述")
        ttk.Button(self.event_tab, text="保存事件记录", style="Accent.TButton", command=self.save_event).pack(anchor="e", pady=(8, 0))

    def _build_thought_form(self):
        self.thought_trigger_var = self._add_labeled_entry(self.thought_tab, "触发原因")
        self.thought_time_var = self._add_labeled_entry(self.thought_tab, "时间")
        self.thought_tags_var = self._add_labeled_entry(self.thought_tab, "标签")
        self.thought_text = self._add_labeled_text(self.thought_tab, "想法内容", height=10)
        ttk.Button(self.thought_tab, text="保存想法记录", style="Accent.TButton", command=self.save_thought).pack(anchor="e", pady=(8, 0))

    def _build_free_form(self):
        self.free_time_var = self._add_labeled_entry(self.free_tab, "时间")
        self.free_tags_var = self._add_labeled_entry(self.free_tab, "标签")
        self.free_text = self._add_labeled_text(self.free_tab, "自由文本", height=12)
        ttk.Button(self.free_tab, text="保存自由文本", style="Accent.TButton", command=self.save_free_text).pack(anchor="e", pady=(8, 0))

    def refresh_dashboard(self):
        stats = self.storage.get_stats()
        self.total_var.set(str(stats["total_records"]))

        if stats["date_range"]["from"]:
            self.range_var.set(f"{stats['date_range']['from']} ~ {stats['date_range']['to']}")
        else:
            self.range_var.set("暂无数据")

        self.sources_var.set(str(len(stats["sources"])))

        for item in self.stats_tree.get_children():
            self.stats_tree.delete(item)

        for source, info in sorted(stats["sources"].items()):
            self.stats_tree.insert("", "end", values=(source, info["count"], info["days"]))

    def refresh_timeline(self):
        try:
            limit = int(self.timeline_limit_var.get().strip() or "50")
        except ValueError:
            messagebox.showerror("时间线", "最近条数必须是整数。")
            return

        records = self.timeline.get_recent(limit)
        output = self.timeline.format_timeline(records)
        self.timeline_text.delete("1.0", "end")
        self.timeline_text.insert("1.0", output)

    def refresh_prehistory_sessions(self):
        sessions = self.prehistory_store.list_sessions()
        self.prehistory_sessions = sessions
        self.prehistory_session_list.delete(0, "end")
        for path in sessions:
            self.prehistory_session_list.insert("end", path.name)

    def start_prehistory_session(self):
        topic = self._selected_prehistory_topic()
        if not topic:
            messagebox.showerror("前史访谈", "请先选择主题。")
            return

        topic_info = TOPICS[topic]
        self.prehistory_session_id = self.prehistory_store.create_session_id(topic)
        self.prehistory_topic = topic
        self.prehistory_questions = [topic_info["opening"], *topic_info["questions"]]
        self.prehistory_question_index = 0
        self.prehistory_last_question = ""
        self.prehistory_waiting_for_followup = False
        self.prehistory_finished = False
        self.prehistory_last_draft = None

        self.prehistory_chat_text.delete("1.0", "end")
        self.prehistory_draft_text.delete("1.0", "end")
        self.prehistory_answer_var.set("")
        self.prehistory_session_var.set(f"当前会话: {self.prehistory_session_id}")
        self._append_prehistory_log(f"开始前史访谈: {topic_info['label']} ({self.prehistory_session_id})")
        self._ask_next_prehistory_question()
        self.refresh_prehistory_sessions()

    def submit_prehistory_answer(self):
        if not self.prehistory_session_id or not self.prehistory_last_question:
            messagebox.showerror("前史访谈", "请先开始一个前史访谈。")
            return
        if self.prehistory_finished:
            messagebox.showerror("前史访谈", "当前访谈已结束。请开始新访谈，或加载已有记录重新分析。")
            return

        answer = self.prehistory_answer_var.get().strip()
        if not answer:
            messagebox.showerror("前史访谈", "回答不能为空。")
            return

        self._append_prehistory_message("你", answer)
        self._append_prehistory_user(answer)
        self.prehistory_answer_var.set("")

        if self.prehistory_waiting_for_followup:
            self.prehistory_waiting_for_followup = False
            self._ask_next_prehistory_question()
            return

        followup = make_prehistory_followup(self.prehistory_last_question, answer)
        if followup:
            self.prehistory_waiting_for_followup = True
            self._append_prehistory_assistant(followup)
            self._append_prehistory_message("AI", followup)
            return

        self._ask_next_prehistory_question()

    def skip_prehistory_question(self):
        if not self.prehistory_session_id or not self.prehistory_last_question:
            messagebox.showerror("前史访谈", "当前没有可跳过的问题。")
            return
        if self.prehistory_finished:
            messagebox.showerror("前史访谈", "当前访谈已结束。")
            return

        self._append_prehistory_message("你", "[跳过]")
        self._append_prehistory_user("[跳过]")
        self.prehistory_answer_var.set("")

        if self.prehistory_waiting_for_followup:
            self.prehistory_waiting_for_followup = False
        self._ask_next_prehistory_question()

    def finish_prehistory_session(self):
        if not self.prehistory_session_id:
            messagebox.showerror("前史访谈", "当前没有进行中的访谈。")
            return

        draft = self._build_current_prehistory_draft()
        if not draft:
            return

        self._render_prehistory_draft(draft)
        self.refresh_prehistory_correction_targets()
        self._append_prehistory_log(f"已生成侧写草稿: {self.prehistory_store.draft_path(self.prehistory_session_id, self.prehistory_topic).name}")
        self.refresh_prehistory_sessions()
        self.prehistory_finished = True

    def load_selected_prehistory_session(self):
        session_path = self._selected_prehistory_session_path()
        if not session_path:
            messagebox.showerror("前史访谈", "请先在左侧选择一条访谈记录。")
            return

        messages = self.prehistory_store.load_session(session_path)
        if not messages:
            messagebox.showerror("前史访谈", "该访谈记录为空或无法读取。")
            return

        self.prehistory_chat_text.delete("1.0", "end")
        for message in messages:
            speaker = "AI" if message.role == "assistant" else "你"
            self._append_prehistory_message(speaker, message.text)

        self.prehistory_session_id = messages[0].session_id
        self.prehistory_topic = messages[0].topic
        self.prehistory_finished = True
        self.prehistory_session_var.set(f"当前会话: {self.prehistory_session_id}")
        self._append_prehistory_log(f"已加载访谈记录: {session_path.name}")

        draft_path = self.prehistory_store.draft_path(self.prehistory_session_id, self.prehistory_topic)
        if draft_path.exists():
            draft = self.prehistory_store.load_draft(draft_path)
            self.prehistory_last_draft = draft
            self._render_prehistory_draft(draft)
            self.refresh_prehistory_correction_targets()
        else:
            self.prehistory_draft_text.delete("1.0", "end")
            self.prehistory_draft_text.insert("1.0", "该会话尚未生成侧写草稿。可点击“重新分析”。")
            self.refresh_prehistory_correction_targets()

    def reanalyze_selected_prehistory_session(self):
        session_path = self._selected_prehistory_session_path()
        if not session_path:
            messagebox.showerror("前史访谈", "请先在左侧选择一条访谈记录。")
            return

        messages = self.prehistory_store.load_session(session_path)
        if not messages:
            messagebox.showerror("前史访谈", "该访谈记录为空或无法读取。")
            return

        draft = self.prehistory_analyzer.build_draft(messages[0].session_id, messages[0].topic, messages)
        self.prehistory_store.save_draft(draft)
        self.prehistory_last_draft = draft
        self._render_prehistory_draft(draft)
        self.refresh_prehistory_correction_targets()
        self._append_prehistory_log(f"已重新分析: {session_path.name}")
        messagebox.showinfo("前史访谈", "已重新生成该访谈的侧写草稿。")

    def build_prehistory_profile(self):
        draft_paths = self.prehistory_store.list_drafts()
        if not draft_paths:
            messagebox.showerror("前史访谈", "还没有前史草稿，无法生成前史底稿。")
            return

        drafts = [self.prehistory_store.load_draft(path) for path in draft_paths]
        corrections = self.prehistory_store.load_corrections()
        profile = PrehistoryProfileBuilder().build(drafts, corrections)
        self.prehistory_store.save_profile(profile)
        self._append_prehistory_log(f"已生成前史底稿: {self.prehistory_store.profile_path.name}")
        self.prehistory_draft_text.delete("1.0", "end")
        self.prehistory_draft_text.insert("1.0", json.dumps(profile, ensure_ascii=False, indent=2))
        messagebox.showinfo("前史访谈", f"已生成前史底稿。\n{self.prehistory_store.profile_path}")

    def refresh_prehistory_correction_targets(self):
        self.prehistory_correction_targets = []
        for item in self.prehistory_correction_tree.get_children():
            self.prehistory_correction_tree.delete(item)
        self.prehistory_correction_old_var.set("")
        self.prehistory_correction_new_var.set("")
        self._set_prehistory_correction_evidence("")

        if not self.prehistory_last_draft:
            return

        for index, pattern in enumerate(self.prehistory_last_draft.get("observed_patterns", [])):
            old_claim = pattern.get("pattern", "")
            confidence = pattern.get("confidence", "")
            evidence = "\n".join(pattern.get("evidence", []))
            label = f"人格模式: {old_claim}"
            self.prehistory_correction_targets.append(
                {
                    "target": f"observed_patterns[{index}]",
                    "target_type": "observed_pattern",
                    "target_key": old_claim,
                    "old_claim": old_claim,
                    "evidence": evidence,
                    "confidence": confidence,
                    "label": label,
                }
            )
            item_id = f"pattern_{index}"
            self.prehistory_correction_tree.insert("", "end", iid=item_id, values=("人格模式", old_claim, confidence))

        for index, signal in enumerate(self.prehistory_last_draft.get("value_signals", [])):
            old_claim = signal.get("value", "")
            confidence = signal.get("importance", "")
            evidence = signal.get("evidence", "")
            label = f"价值信号: {old_claim}"
            self.prehistory_correction_targets.append(
                {
                    "target": f"value_signals[{index}]",
                    "target_type": "value_signal",
                    "target_key": old_claim,
                    "old_claim": old_claim,
                    "evidence": evidence,
                    "confidence": confidence,
                    "label": label,
                }
            )
            item_id = f"value_{index}"
            self.prehistory_correction_tree.insert("", "end", iid=item_id, values=("价值信号", old_claim, confidence))

    def populate_prehistory_correction_form(self):
        selection = self.prehistory_correction_tree.selection()
        if not selection:
            return
        target = self._prehistory_correction_target_by_iid(selection[0])
        if not target:
            return
        self.prehistory_correction_old_var.set(target["old_claim"])
        self.prehistory_correction_new_var.set(target["old_claim"])
        self.prehistory_correction_reason_var.set("用户纠偏")
        self._set_prehistory_correction_evidence(target.get("evidence", ""))

    def save_prehistory_correction(self):
        if not self.prehistory_session_id:
            messagebox.showerror("前史访谈", "请先加载一个已有草稿的访谈记录。")
            return

        selection = self.prehistory_correction_tree.selection()
        if not selection:
            messagebox.showerror("前史访谈", "请先选中一条要纠偏的结论。")
            return

        target = self._prehistory_correction_target_by_iid(selection[0])
        if not target:
            messagebox.showerror("前史访谈", "没有找到选中的纠偏目标。")
            return
        new_claim = self.prehistory_correction_new_var.get().strip()
        reason = self.prehistory_correction_reason_var.get().strip() or "用户纠偏"
        if not new_claim:
            messagebox.showerror("前史访谈", "更准确的说法不能为空。")
            return

        correction = PrehistoryCorrection(
            id=generate_correction_id(),
            timestamp=MemoryRecord.now_iso(),
            session_id=self.prehistory_session_id,
            target=target["target"],
            target_type=target["target_type"],
            target_key=target["target_key"],
            old_claim=target["old_claim"],
            new_claim=new_claim,
            reason=reason,
        )
        self.prehistory_store.append_correction(correction)
        self._append_prehistory_log(f"已保存纠偏: {target['label']} -> {new_claim}")
        messagebox.showinfo("前史访谈", "纠偏已保存。点击“生成前史底稿”后会把这条纠偏应用到 profile。")

    def _prehistory_correction_target_by_iid(self, iid: str) -> dict | None:
        if "_" not in iid:
            return None
        kind, raw_index = iid.split("_", 1)
        if not raw_index.isdigit():
            return None
        index = int(raw_index)
        target_type = "observed_pattern" if kind == "pattern" else "value_signal"
        matches = [target for target in self.prehistory_correction_targets if target["target_type"] == target_type]
        if index >= len(matches):
            return None
        return matches[index]

    def _set_prehistory_correction_evidence(self, text: str):
        self.prehistory_correction_evidence_text.configure(state="normal")
        self.prehistory_correction_evidence_text.delete("1.0", "end")
        self.prehistory_correction_evidence_text.insert("1.0", text or "暂无证据")
        self.prehistory_correction_evidence_text.configure(state="disabled")

    def _ask_next_prehistory_question(self):
        if self.prehistory_question_index >= len(self.prehistory_questions):
            self.finish_prehistory_session()
            return

        question = self.prehistory_questions[self.prehistory_question_index]
        self.prehistory_question_index += 1
        self.prehistory_last_question = question
        self.prehistory_waiting_for_followup = False
        self._append_prehistory_assistant(question)
        self._append_prehistory_message("AI", question)

    def _append_prehistory_assistant(self, text: str):
        self.prehistory_store.append_message(
            PrehistoryMessage(
                session_id=self.prehistory_session_id,
                timestamp=MemoryRecord.now_iso(),
                role="assistant",
                topic=self.prehistory_topic,
                text=text,
            )
        )

    def _append_prehistory_user(self, text: str):
        self.prehistory_store.append_message(
            PrehistoryMessage(
                session_id=self.prehistory_session_id,
                timestamp=MemoryRecord.now_iso(),
                role="user",
                topic=self.prehistory_topic,
                text=text,
            )
        )

    def _build_current_prehistory_draft(self) -> dict | None:
        session_path = self.prehistory_store.session_path(self.prehistory_session_id, self.prehistory_topic)
        messages = self.prehistory_store.load_session(session_path)
        if not messages:
            messagebox.showerror("前史访谈", "当前访谈没有可分析内容。")
            return None

        draft = self.prehistory_analyzer.build_draft(self.prehistory_session_id, self.prehistory_topic, messages)
        self.prehistory_store.save_draft(draft)
        self.prehistory_last_draft = draft
        return draft

    def _render_prehistory_draft(self, draft: dict):
        self.prehistory_draft_text.delete("1.0", "end")
        self.prehistory_draft_text.insert("1.0", json.dumps(draft, ensure_ascii=False, indent=2))

    def _append_prehistory_message(self, speaker: str, text: str):
        self.prehistory_chat_text.insert("end", f"{speaker}: {text}\n\n")
        self.prehistory_chat_text.see("end")

    def _append_prehistory_log(self, message: str):
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.prehistory_log_text.insert("end", f"[{timestamp}] {message}\n")
        self.prehistory_log_text.see("end")

    def _selected_prehistory_topic(self) -> str:
        label = self.prehistory_topic_var.get().strip()
        for topic, info in TOPICS.items():
            if info["label"] == label:
                return topic
        return ""

    def _selected_prehistory_session_path(self) -> Path | None:
        selection = self.prehistory_session_list.curselection()
        if not selection:
            return None
        index = selection[0]
        if not hasattr(self, "prehistory_sessions") or index >= len(self.prehistory_sessions):
            return None
        return self.prehistory_sessions[index]

    def choose_wechat_file(self):
        file_path = filedialog.askopenfilename(
            title="选择微信数据库文件",
            filetypes=[("SQLite DB", "*.db"), ("All Files", "*.*")],
        )
        if file_path:
            self.wechat_path_var.set(file_path)
            self._append_wechat_log(f"已选择文件: {file_path}")

    def choose_wechat_directory(self):
        directory = filedialog.askdirectory(title="选择微信数据库目录")
        if directory:
            self.wechat_path_var.set(directory)
            self._append_wechat_log(f"已选择目录: {directory}")

    def import_wechat_auto(self):
        self._append_wechat_log("开始自动导入，尝试读取当前登录的微信客户端 ...")
        collector = self._make_wechat_collector()
        result = collector.collect(mode="auto")
        self._handle_wechat_result(result)

    def import_wechat_from_path(self):
        db_path = self.wechat_path_var.get().strip()
        if not db_path:
            messagebox.showerror("微信导入", "请先选择数据库文件或目录。")
            return

        self._append_wechat_log(f"开始按路径导入: {db_path}")
        collector = self._make_wechat_collector()
        result = collector.collect_from_path(
            db_path=db_path,
            include_groups=self.wechat_include_groups_var.get(),
            exclude_chats=parse_tags(self.wechat_exclude_var.get()),
        )
        self._handle_wechat_result(result)

    def _make_wechat_collector(self) -> WeChatCollector:
        config = {
            "collector": {
                "wechat": {
                    "db_path": self.wechat_path_var.get().strip(),
                    "include_groups": self.wechat_include_groups_var.get(),
                    "exclude_chats": parse_tags(self.wechat_exclude_var.get()),
                }
            }
        }
        return WeChatCollector(self.storage, config)

    def _handle_wechat_result(self, result: dict):
        if "error" in result:
            error_message = result["error"]
            self._append_wechat_log(f"导入失败: {error_message}")
            if "pywxdump" in error_message or "install_wechat_import.bat" in error_message:
                error_message = (
                    f"{error_message}\n\n"
                    "建议操作：\n"
                    "1. 点击“安装自动导入组件”；\n"
                    "2. 点击“运行导入诊断”查看环境是否正常；\n"
                    "3. 或者直接选择已解密的数据库文件/目录，使用“从路径导入”。"
                )
            messagebox.showerror("微信导入", error_message)
            return

        self.refresh_dashboard()
        self.refresh_timeline()
        summary = (
            f"导入完成: 获取 {result.get('total_fetched', 0)} 条, "
            f"保存 {result.get('saved', 0)} 条, "
            f"重复 {result.get('duplicated', 0)} 条"
        )
        self._append_wechat_log(summary)
        messagebox.showinfo("微信导入", summary)

    def _append_wechat_log(self, message: str):
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.wechat_log_text.insert("end", f"[{timestamp}] {message}\n")
        self.wechat_log_text.see("end")

    def install_wechat_support(self):
        script_path = Path(__file__).parent / "install_wechat_import.bat"
        if not script_path.exists():
            messagebox.showerror("安装自动导入组件", "未找到 install_wechat_import.bat。")
            return

        try:
            os.startfile(str(script_path))
        except OSError as exc:
            messagebox.showerror("安装自动导入组件", f"无法启动安装脚本：{exc}")
            return

        self._append_wechat_log("已打开安装脚本。安装完成后，回到此页点击“自动导入”即可。")
        messagebox.showinfo(
            "安装自动导入组件",
            "安装脚本已打开。\n\n安装完成后，回到当前窗口，点击“自动导入”即可。",
        )

    def run_wechat_diagnosis(self):
        script_path = Path(__file__).parent / "diagnose_wechat_import.bat"
        if not script_path.exists():
            messagebox.showerror("运行导入诊断", "未找到 diagnose_wechat_import.bat。")
            return

        try:
            os.startfile(str(script_path))
        except OSError as exc:
            messagebox.showerror("运行导入诊断", f"无法启动诊断脚本：{exc}")
            return

        self._append_wechat_log("已打开微信导入诊断脚本。诊断结果会显示在新窗口里。")
        messagebox.showinfo(
            "运行导入诊断",
            "诊断脚本已打开。\n\n请把诊断窗口里的结果发给我，我可以继续定位自动导入失败的具体原因。",
        )

    def _save_record(self, record: MemoryRecord, success_title: str):
        saved = self.storage.save_record(record)
        if not saved:
            messagebox.showwarning(success_title, f"记录已存在，未重复写入。\nID: {record.id}")
            return

        self.refresh_dashboard()
        self.refresh_timeline()
        messagebox.showinfo(success_title, f"已保存记录。\nID: {record.id}")

    def save_book(self):
        title = self.book_title_var.get().strip()
        author = self.book_author_var.get().strip()
        notes = self.book_notes_text.get("1.0", "end").strip()
        if not title or not author:
            messagebox.showerror("读书记录", "书名和作者不能为空。")
            return

        try:
            timestamp = parse_time_input(self.book_time_var.get())
        except ValueError as exc:
            messagebox.showerror("读书记录", str(exc))
            return

        rating = None
        rating_value = self.book_rating_var.get().strip()
        if rating_value:
            if not rating_value.isdigit() or not 1 <= int(rating_value) <= 10:
                messagebox.showerror("读书记录", "评分必须是 1 到 10 的整数。")
                return
            rating = int(rating_value)

        tags = parse_tags(self.book_tags_var.get())
        quotes = [item.strip() for item in self.book_quotes_var.get().split("|") if item.strip()]
        content = BookContent(
            title=title,
            author=author,
            chapter=self.book_chapter_var.get().strip(),
            notes=notes,
            quotes=quotes,
            rating=rating,
        )
        record = MemoryRecord(
            id=MemoryRecord.generate_id("book"),
            timestamp=timestamp,
            collected_at=MemoryRecord.now_iso(),
            source=MemorySource.BOOK.value,
            type=MemoryType.READING.value,
            content=content.to_dict(),
            metadata={"topics": tags, "emotions": []},
            tags=tags + ["reading"],
        )
        self._save_record(record, "读书记录")
        self._clear_book_form()

    def save_event(self):
        title = self.event_title_var.get().strip()
        description = self.event_desc_text.get("1.0", "end").strip()
        if not title or not description:
            messagebox.showerror("事件记录", "事件标题和描述不能为空。")
            return

        try:
            timestamp = parse_time_input(self.event_time_var.get())
        except ValueError as exc:
            messagebox.showerror("事件记录", str(exc))
            return

        people = parse_tags(self.event_people_var.get())
        tags = parse_tags(self.event_tags_var.get())
        content = EventContent(
            title=title,
            description=description,
            location=self.event_location_var.get().strip(),
            people=people,
        )
        record = MemoryRecord(
            id=MemoryRecord.generate_id("event"),
            timestamp=timestamp,
            collected_at=MemoryRecord.now_iso(),
            source=MemorySource.MANUAL.value,
            type=MemoryType.EVENT.value,
            content=content.to_dict(),
            metadata={"participants": people, "context": self.event_location_var.get().strip()},
            tags=tags + ["event"],
        )
        self._save_record(record, "事件记录")
        self._clear_event_form()

    def save_thought(self):
        text = self.thought_text.get("1.0", "end").strip()
        if not text:
            messagebox.showerror("想法记录", "想法内容不能为空。")
            return

        try:
            timestamp = parse_time_input(self.thought_time_var.get())
        except ValueError as exc:
            messagebox.showerror("想法记录", str(exc))
            return

        tags = parse_tags(self.thought_tags_var.get())
        content = ThoughtContent(text=text, trigger=self.thought_trigger_var.get().strip())
        record = MemoryRecord(
            id=MemoryRecord.generate_id("thought"),
            timestamp=timestamp,
            collected_at=MemoryRecord.now_iso(),
            source=MemorySource.THOUGHT.value,
            type=MemoryType.THOUGHT.value,
            content=content.to_dict(),
            metadata={"emotions": []},
            tags=tags + ["thought"],
        )
        self._save_record(record, "想法记录")
        self._clear_thought_form()

    def save_free_text(self):
        text = self.free_text.get("1.0", "end").strip()
        if not text:
            messagebox.showerror("自由文本", "自由文本不能为空。")
            return

        try:
            timestamp = parse_time_input(self.free_time_var.get())
        except ValueError as exc:
            messagebox.showerror("自由文本", str(exc))
            return

        tags = parse_tags(self.free_tags_var.get())
        content = ThoughtContent(text=text, trigger="")
        record = MemoryRecord(
            id=MemoryRecord.generate_id("manual"),
            timestamp=timestamp,
            collected_at=MemoryRecord.now_iso(),
            source=MemorySource.MANUAL.value,
            type=MemoryType.REFLECTION.value,
            content=content.to_dict(),
            metadata={},
            tags=tags,
        )
        self._save_record(record, "自由文本")
        self._clear_free_form()

    def _clear_book_form(self):
        for variable in (
            self.book_title_var,
            self.book_author_var,
            self.book_chapter_var,
            self.book_time_var,
            self.book_rating_var,
            self.book_tags_var,
            self.book_quotes_var,
        ):
            variable.set("")
        self.book_notes_text.delete("1.0", "end")

    def _clear_event_form(self):
        for variable in (
            self.event_title_var,
            self.event_location_var,
            self.event_people_var,
            self.event_time_var,
            self.event_tags_var,
        ):
            variable.set("")
        self.event_desc_text.delete("1.0", "end")

    def _clear_thought_form(self):
        for variable in (
            self.thought_trigger_var,
            self.thought_time_var,
            self.thought_tags_var,
        ):
            variable.set("")
        self.thought_text.delete("1.0", "end")

    def _clear_free_form(self):
        self.free_time_var.set("")
        self.free_tags_var.set("")
        self.free_text.delete("1.0", "end")


def launch_gui():
    root = tk.Tk()
    MemorySaveGUI(root)
    root.mainloop()


if __name__ == "__main__":
    launch_gui()
