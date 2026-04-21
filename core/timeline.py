# MemorySave - 时间线管理

from datetime import datetime
from typing import Optional

from .models import MemoryRecord
from .storage import MemoryStorage


class Timeline:
    """时间线管理器 - 提供按时间查询和浏览记忆的能力"""

    def __init__(self, storage: MemoryStorage):
        self.storage = storage

    def get_day(self, date_str: str) -> list[MemoryRecord]:
        """获取某天的所有记忆"""
        return self.storage.load_records(date_from=date_str, date_to=date_str)

    def get_range(
        self,
        date_from: str,
        date_to: str,
        source: Optional[str] = None,
    ) -> list[MemoryRecord]:
        """获取日期范围内的记忆"""
        return self.storage.load_records(
            source=source, date_from=date_from, date_to=date_to
        )

    def get_recent(self, limit: int = 50) -> list[MemoryRecord]:
        """获取最近的 N 条记忆"""
        return self.storage.load_records(limit=limit)

    def search_by_tag(self, tag: str) -> list[MemoryRecord]:
        """按标签搜索记忆"""
        all_records = self.storage.load_records()
        return [r for r in all_records if tag in r.tags]

    def search_by_text(self, keyword: str) -> list[MemoryRecord]:
        """按关键词搜索记忆内容"""
        all_records = self.storage.load_records()
        results = []
        for r in all_records:
            content_str = str(r.content).lower()
            if keyword.lower() in content_str:
                results.append(r)
        return results

    def format_timeline(self, records: list[MemoryRecord]) -> str:
        """将记忆列表格式化为可读的时间线文本"""
        if not records:
            return "（没有记忆记录）"

        lines = []
        current_date = ""
        for r in records:
            dt = datetime.fromisoformat(r.timestamp)
            date_str = dt.strftime("%Y-%m-%d")
            time_str = dt.strftime("%H:%M")

            if date_str != current_date:
                current_date = date_str
                lines.append(f"\n## {date_str}")

            source_label = {
                "wechat": "微信",
                "book": "读书",
                "manual": "手动",
                "thought": "想法",
            }.get(r.source, r.source)

            summary = self._record_summary(r)
            lines.append(f"  {time_str} [{source_label}] {summary}")

        return "\n".join(lines)

    def _record_summary(self, record: MemoryRecord) -> str:
        """生成单条记忆的摘要"""
        content = record.content
        if record.source == "wechat":
            direction = "→" if content.get("direction") == "sent" else "←"
            text = content.get("text", "")
            if len(text) > 60:
                text = text[:60] + "..."
            return f"{content.get('chat_name', '?')} {direction} {text}"
        elif record.source == "book":
            return f"《{content.get('title', '?')}》{content.get('notes', '')[:40]}"
        elif record.type == "thought":
            text = content.get("text", "")
            return text[:60] + ("..." if len(text) > 60 else "")
        elif record.type == "event":
            return content.get("title", "")[:60]
        return str(content)[:60]
