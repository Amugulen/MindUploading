# MemorySave - 手动记忆导入 CLI

import sys
from datetime import datetime

from core.models import (
    MemoryRecord,
    BookContent,
    EventContent,
    ThoughtContent,
    MemorySource,
    MemoryType,
    CST,
)
from core.storage import MemoryStorage


class ManualImporter:
    """手动记忆导入器 - 交互式 CLI"""

    def __init__(self, storage: MemoryStorage):
        self.storage = storage

    def run(self):
        """启动交互式导入"""
        print("\n=== MemorySave 手动记忆导入 ===\n")
        print("选择要导入的记忆类型:")
        print("  [1] 读书笔记")
        print("  [2] 线下事件/经历")
        print("  [3] 想法/反思")
        print("  [4] 自由文本")
        print("  [q] 退出\n")

        choice = input("> ").strip()

        importers = {
            "1": self.import_book,
            "2": self.import_event,
            "3": self.import_thought,
            "4": self.import_freetext,
        }

        if choice == "q":
            return
        elif choice in importers:
            record = importers[choice]()
            if record:
                saved = self.storage.save_record(record)
                if saved:
                    print(f"\n✓ 已保存记忆: {record.id}")
                else:
                    print(f"\n! 记忆已存在（重复）: {record.id}")

                # 继续导入？
                again = input("\n继续导入？[y/N] ").strip().lower()
                if again == "y":
                    self.run()
        else:
            print("无效选择")
            self.run()

    def import_book(self) -> MemoryRecord:
        """导入读书笔记"""
        print("\n--- 导入读书笔记 ---\n")

        title = input("书名: ").strip()
        author = input("作者: ").strip()
        chapter = input("章节（可选，回车跳过）: ").strip()

        # 时间处理
        time_input = input("阅读时间段 (格式: 2024-01-01 或 2024-01-01~2024-01-10): ").strip()
        timestamp = self._parse_time_input(time_input)

        notes = input("笔记/感想: ").strip()

        quotes_input = input("摘录句子（多条用 | 分隔，可选）: ").strip()
        quotes = [q.strip() for q in quotes_input.split("|") if q.strip()] if quotes_input else []

        rating_input = input("评分 1-10（可选，回车跳过）: ").strip()
        rating = int(rating_input) if rating_input.isdigit() else None

        tags_input = input("标签（逗号分隔）: ").strip()
        tags = [t.strip() for t in tags_input.split(",") if t.strip()] if tags_input else []

        content = BookContent(
            title=title,
            author=author,
            chapter=chapter,
            notes=notes,
            quotes=quotes,
            rating=rating,
        )

        return MemoryRecord(
            id=MemoryRecord.generate_id("book"),
            timestamp=timestamp,
            collected_at=MemoryRecord.now_iso(),
            source=MemorySource.BOOK.value,
            type=MemoryType.READING.value,
            content=content.to_dict(),
            metadata={
                "topics": tags,
                "emotions": [],
            },
            tags=tags + ["reading"],
        )

    def import_event(self) -> MemoryRecord:
        """导入线下事件"""
        print("\n--- 导入线下事件 ---\n")

        title = input("事件标题: ").strip()
        description = input("描述: ").strip()
        location = input("地点（可选）: ").strip()

        people_input = input("相关人物（逗号分隔，可选）: ").strip()
        people = [p.strip() for p in people_input.split(",") if p.strip()] if people_input else []

        time_input = input("发生时间 (格式: 2024-01-15 或 2024-01-15 14:30): ").strip()
        timestamp = self._parse_time_input(time_input)

        tags_input = input("标签（逗号分隔）: ").strip()
        tags = [t.strip() for t in tags_input.split(",") if t.strip()] if tags_input else []

        content = EventContent(
            title=title,
            description=description,
            location=location,
            people=people,
        )

        return MemoryRecord(
            id=MemoryRecord.generate_id("event"),
            timestamp=timestamp,
            collected_at=MemoryRecord.now_iso(),
            source=MemorySource.MANUAL.value,
            type=MemoryType.EVENT.value,
            content=content.to_dict(),
            metadata={
                "participants": people,
                "context": location,
            },
            tags=tags + ["event"],
        )

    def import_thought(self) -> MemoryRecord:
        """导入想法/反思"""
        print("\n--- 记录想法/反思 ---\n")

        text = input("你的想法: ").strip()
        trigger = input("触发原因（可选）: ").strip()

        time_input = input("时间（回车=现在, 或输入 2024-01-15 14:30）: ").strip()
        if time_input:
            timestamp = self._parse_time_input(time_input)
        else:
            timestamp = MemoryRecord.now_iso()

        tags_input = input("标签（逗号分隔，可选）: ").strip()
        tags = [t.strip() for t in tags_input.split(",") if t.strip()] if tags_input else []

        content = ThoughtContent(text=text, trigger=trigger)

        return MemoryRecord(
            id=MemoryRecord.generate_id("thought"),
            timestamp=timestamp,
            collected_at=MemoryRecord.now_iso(),
            source=MemorySource.THOUGHT.value,
            type=MemoryType.THOUGHT.value,
            content=content.to_dict(),
            metadata={"emotions": []},
            tags=tags + ["thought"],
        )

    def import_freetext(self) -> MemoryRecord:
        """导入自由文本"""
        print("\n--- 自由文本记录 ---")
        print("（输入内容，空行结束）\n")

        lines = []
        while True:
            line = input()
            if line == "":
                break
            lines.append(line)
        text = "\n".join(lines)

        time_input = input("\n时间（回车=现在）: ").strip()
        if time_input:
            timestamp = self._parse_time_input(time_input)
        else:
            timestamp = MemoryRecord.now_iso()

        tags_input = input("标签（逗号分隔，可选）: ").strip()
        tags = [t.strip() for t in tags_input.split(",") if t.strip()] if tags_input else []

        content = ThoughtContent(text=text, trigger="")

        return MemoryRecord(
            id=MemoryRecord.generate_id("manual"),
            timestamp=timestamp,
            collected_at=MemoryRecord.now_iso(),
            source=MemorySource.MANUAL.value,
            type=MemoryType.REFLECTION.value,
            content=content.to_dict(),
            metadata={},
            tags=tags,
        )

    def _parse_time_input(self, time_str: str) -> str:
        """解析用户输入的时间字符串为 ISO 格式

        支持格式:
        - 2024-01-15
        - 2024-01-15 14:30
        - 2024-01-01~2024-01-10 (取开始日期)
        """
        if not time_str:
            return MemoryRecord.now_iso()

        # 时间范围，取开始时间
        if "~" in time_str:
            time_str = time_str.split("~")[0].strip()

        formats = [
            "%Y-%m-%d %H:%M",
            "%Y-%m-%d %H:%M:%S",
            "%Y-%m-%d",
            "%Y/%m/%d %H:%M",
            "%Y/%m/%d",
        ]

        for fmt in formats:
            try:
                dt = datetime.strptime(time_str, fmt)
                return dt.replace(tzinfo=CST).isoformat()
            except ValueError:
                continue

        # 解析失败，返回当前时间
        print(f"  (时间格式无法解析: '{time_str}'，使用当前时间)")
        return MemoryRecord.now_iso()
