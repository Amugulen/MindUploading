# MemorySave - 个人记忆保留系统
# 核心数据模型

import uuid
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone, timedelta
from typing import Optional
from enum import Enum
import json


# 北京时间
CST = timezone(timedelta(hours=8))


class MemorySource(str, Enum):
    WECHAT = "wechat"
    MANUAL = "manual"
    BOOK = "book"
    BROWSER = "browser"
    THOUGHT = "thought"


class MemoryType(str, Enum):
    CONVERSATION = "conversation"
    THOUGHT = "thought"
    READING = "reading"
    EVENT = "event"
    REFLECTION = "reflection"


class WeChatMsgType(str, Enum):
    TEXT = "text"
    IMAGE = "image"
    VOICE = "voice"
    VIDEO = "video"
    LINK = "link"
    FILE = "file"
    EMOJI = "emoji"
    SYSTEM = "system"


@dataclass
class MemoryMetadata:
    participants: list[str] = field(default_factory=list)
    context: str = ""
    topics: list[str] = field(default_factory=list)
    emotions: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class MemoryRecord:
    """统一记忆记录格式 - 所有来源的记忆都转化为此格式"""
    id: str
    timestamp: str          # 事件发生的真实时间 ISO 8601
    collected_at: str       # 系统采集/录入时间 ISO 8601
    source: str             # MemorySource
    type: str               # MemoryType
    content: dict           # 内容，结构因 type 而异
    metadata: dict = field(default_factory=dict)
    tags: list[str] = field(default_factory=list)

    @staticmethod
    def generate_id(prefix: str = "") -> str:
        short_uuid = uuid.uuid4().hex[:12]
        if prefix:
            return f"{prefix}_{short_uuid}"
        return short_uuid

    @staticmethod
    def now_iso() -> str:
        return datetime.now(CST).isoformat()

    def to_dict(self) -> dict:
        return asdict(self)

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False)

    @classmethod
    def from_dict(cls, data: dict) -> "MemoryRecord":
        return cls(**data)

    @classmethod
    def from_json(cls, json_str: str) -> "MemoryRecord":
        return cls.from_dict(json.loads(json_str))


@dataclass
class WeChatContent:
    """微信消息内容结构"""
    chat_type: str          # private | group
    chat_name: str
    chat_id: str
    direction: str          # sent | received
    sender_name: str
    msg_type: str           # WeChatMsgType
    text: str
    media_path: Optional[str] = None

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class BookContent:
    """读书记忆内容结构"""
    title: str
    author: str
    chapter: str = ""
    notes: str = ""
    quotes: list[str] = field(default_factory=list)
    rating: Optional[int] = None

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class EventContent:
    """线下事件内容结构"""
    title: str
    description: str
    location: str = ""
    people: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class ThoughtContent:
    """自由想法/反思内容结构"""
    text: str
    trigger: str = ""       # 触发这个想法的原因

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class PersonaProfile:
    """人格档案"""
    version: int = 1
    updated_at: str = ""
    identity: dict = field(default_factory=lambda: {
        "name": "",
        "self_description": ""
    })
    personality: dict = field(default_factory=lambda: {
        "traits": [],
        "values": [],
        "communication_style": "",
        "humor_style": "",
        "thinking_patterns": []
    })
    preferences: dict = field(default_factory=lambda: {
        "topics_of_interest": [],
        "dislikes": [],
        "habits": []
    })
    relationships: dict = field(default_factory=dict)
    knowledge_domains: list[str] = field(default_factory=list)
    catchphrases: list[str] = field(default_factory=list)
    worldview: str = ""

    def to_dict(self) -> dict:
        return asdict(self)

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2)

    @classmethod
    def from_dict(cls, data: dict) -> "PersonaProfile":
        return cls(**data)

    @classmethod
    def from_json(cls, json_str: str) -> "PersonaProfile":
        return cls.from_dict(json.loads(json_str))


@dataclass
class PersonaCorrection:
    """宿主修正记录"""
    id: str
    timestamp: str
    field: str              # 被修正的字段路径
    old_value: str
    new_value: str
    reason: str             # 修正原因

    def to_dict(self) -> dict:
        return asdict(self)

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False)
