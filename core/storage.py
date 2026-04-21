# MemorySave - 存储引擎
# V1: 基于 JSONL 文件的存储

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Optional

from .models import MemoryRecord, PersonaProfile, PersonaCorrection, CST


class MemoryStorage:
    """文件存储引擎 - 按日期和来源组织 JSONL 文件"""

    def __init__(self, data_dir: str = "./data"):
        self.data_dir = Path(data_dir)
        self.raw_dir = self.data_dir / "raw"
        self.index_dir = self.data_dir / "index"
        self.persona_dir = self.data_dir / "persona"
        self.state_dir = self.data_dir / "state"
        self._ensure_dirs()

    def _ensure_dirs(self):
        for d in [self.raw_dir, self.index_dir, self.persona_dir, self.state_dir]:
            d.mkdir(parents=True, exist_ok=True)

    def _get_raw_path(self, source: str, date_str: str) -> Path:
        """获取原始数据文件路径: raw/{source}/{date}.jsonl"""
        source_dir = self.raw_dir / source
        source_dir.mkdir(parents=True, exist_ok=True)
        return source_dir / f"{date_str}.jsonl"

    def _date_from_timestamp(self, timestamp: str) -> str:
        """从 ISO 时间戳提取日期字符串"""
        dt = datetime.fromisoformat(timestamp)
        return dt.strftime("%Y-%m-%d")

    # ---- 写入 ----

    def save_record(self, record: MemoryRecord) -> bool:
        """保存单条记忆记录，返回是否为新记录（非重复）"""
        date_str = self._date_from_timestamp(record.timestamp)
        file_path = self._get_raw_path(record.source, date_str)

        # 去重检查
        if self._record_exists(file_path, record.id):
            return False

        with open(file_path, "a", encoding="utf-8") as f:
            f.write(record.to_json() + "\n")

        # 更新索引
        self._update_index(record)
        return True

    def save_records(self, records: list[MemoryRecord]) -> dict:
        """批量保存，返回统计 {saved: int, duplicated: int}"""
        saved = 0
        duplicated = 0
        for record in records:
            if self.save_record(record):
                saved += 1
            else:
                duplicated += 1
        return {"saved": saved, "duplicated": duplicated}

    def _record_exists(self, file_path: Path, record_id: str) -> bool:
        """检查记录是否已存在（去重）"""
        if not file_path.exists():
            return False
        with open(file_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    data = json.loads(line)
                    if data.get("id") == record_id:
                        return True
                except json.JSONDecodeError:
                    continue
        return False

    def _update_index(self, record: MemoryRecord):
        """更新时间线索引"""
        index_path = self.index_dir / "timeline.jsonl"
        entry = {
            "id": record.id,
            "timestamp": record.timestamp,
            "source": record.source,
            "type": record.type,
            "summary": self._make_summary(record),
        }
        with open(index_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")

    def _make_summary(self, record: MemoryRecord) -> str:
        """生成记录摘要用于索引"""
        content = record.content
        if record.source == "wechat":
            direction = "→" if content.get("direction") == "sent" else "←"
            text = content.get("text", "")[:50]
            return f"[{content.get('chat_name', '?')}] {direction} {text}"
        elif record.source == "book":
            return f"读书: {content.get('title', '?')}"
        elif record.type == "thought":
            return content.get("text", "")[:60]
        elif record.type == "event":
            return content.get("title", "")[:60]
        return str(content)[:60]

    # ---- 读取 ----

    def load_records(
        self,
        source: Optional[str] = None,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
        limit: int = 0,
    ) -> list[MemoryRecord]:
        """加载记忆记录，支持按来源和日期范围过滤"""
        records = []

        if source:
            sources = [source]
        else:
            sources = [
                d.name
                for d in self.raw_dir.iterdir()
                if d.is_dir()
            ]

        for src in sources:
            src_dir = self.raw_dir / src
            if not src_dir.exists():
                continue
            for file_path in sorted(src_dir.glob("*.jsonl")):
                date_str = file_path.stem  # e.g. "2024-01-15"
                if date_from and date_str < date_from:
                    continue
                if date_to and date_str > date_to:
                    continue
                records.extend(self._load_file(file_path))

        # 按事件时间排序
        records.sort(key=lambda r: r.timestamp)

        if limit > 0:
            records = records[-limit:]  # 取最近的 N 条

        return records

    def _load_file(self, file_path: Path) -> list[MemoryRecord]:
        """从 JSONL 文件加载记录"""
        records = []
        if not file_path.exists():
            return records
        with open(file_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    records.append(MemoryRecord.from_json(line))
                except (json.JSONDecodeError, TypeError):
                    continue
        return records

    def load_timeline(self, limit: int = 100) -> list[dict]:
        """加载时间线索引"""
        index_path = self.index_dir / "timeline.jsonl"
        if not index_path.exists():
            return []
        entries = []
        with open(index_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    entries.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
        entries.sort(key=lambda e: e["timestamp"])
        if limit > 0:
            entries = entries[-limit:]
        return entries

    # ---- 统计 ----

    def get_stats(self) -> dict:
        """获取记忆统计信息"""
        stats = {"total_records": 0, "sources": {}, "date_range": {"from": None, "to": None}}
        for src_dir in self.raw_dir.iterdir():
            if not src_dir.is_dir():
                continue
            source_name = src_dir.name
            count = 0
            dates = []
            for file_path in src_dir.glob("*.jsonl"):
                dates.append(file_path.stem)
                with open(file_path, "r", encoding="utf-8") as f:
                    count += sum(1 for line in f if line.strip())
            stats["sources"][source_name] = {
                "count": count,
                "days": len(dates),
            }
            stats["total_records"] += count
            if dates:
                dates.sort()
                if stats["date_range"]["from"] is None or dates[0] < stats["date_range"]["from"]:
                    stats["date_range"]["from"] = dates[0]
                if stats["date_range"]["to"] is None or dates[-1] > stats["date_range"]["to"]:
                    stats["date_range"]["to"] = dates[-1]
        return stats

    # ---- 人格档案 ----

    def load_persona(self) -> PersonaProfile:
        """加载人格档案"""
        profile_path = self.persona_dir / "profile.json"
        if profile_path.exists():
            with open(profile_path, "r", encoding="utf-8") as f:
                return PersonaProfile.from_json(f.read())
        return PersonaProfile()

    def save_persona(self, profile: PersonaProfile):
        """保存人格档案"""
        profile.updated_at = MemoryRecord.now_iso()
        profile_path = self.persona_dir / "profile.json"
        with open(profile_path, "w", encoding="utf-8") as f:
            f.write(profile.to_json())

    def add_correction(self, correction: PersonaCorrection):
        """记录人格修正"""
        corr_path = self.persona_dir / "corrections.jsonl"
        with open(corr_path, "a", encoding="utf-8") as f:
            f.write(correction.to_json() + "\n")

    def load_corrections(self) -> list[PersonaCorrection]:
        """加载所有人格修正记录"""
        corr_path = self.persona_dir / "corrections.jsonl"
        if not corr_path.exists():
            return []
        corrections = []
        with open(corr_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    data = json.loads(line)
                    corrections.append(PersonaCorrection(**data))
                except (json.JSONDecodeError, TypeError):
                    continue
        return corrections

    # ---- 采集器状态 ----

    def load_collector_state(self) -> dict:
        """加载采集器状态（上次采集位置等）"""
        state_path = self.state_dir / "collector_state.json"
        if state_path.exists():
            with open(state_path, "r", encoding="utf-8") as f:
                return json.load(f)
        return {"wechat": {"last_msg_time": None, "last_run": None}}

    def save_collector_state(self, state: dict):
        """保存采集器状态"""
        state_path = self.state_dir / "collector_state.json"
        with open(state_path, "w", encoding="utf-8") as f:
            json.dump(state, f, ensure_ascii=False, indent=2)
