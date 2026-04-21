"""Pre-history interview storage and profile building."""

from __future__ import annotations

import json
import uuid
from dataclasses import dataclass, asdict
from datetime import datetime
from pathlib import Path
from typing import Any

from .models import MemoryRecord


TOPICS: dict[str, dict[str, Any]] = {
    "growth_environment": {
        "label": "成长环境",
        "opening": "你小时候家里一般怎么处理冲突？",
        "questions": [
            "你小时候更怕犯错，还是更怕让别人失望？",
            "家里有没有什么默认规则，是没人明说但大家都知道的？",
            "你小时候觉得自己在家里更像什么角色？",
            "你小时候最常被夸什么，又最常被批评什么？",
        ],
        "dimensions": ["conflict_style", "authority_attitude", "safety_source", "family_role"],
    },
    "turning_points": {
        "label": "关键转折",
        "opening": "你有没有某个时刻之后，明显觉得自己变了？",
        "questions": [
            "有哪件事改变了你对人或世界的看法？",
            "你有没有从某次失败里形成一个长期习惯？",
            "你有没有一个“从那以后我就不再...”的经历？",
            "你现在回看那个阶段，会怎么评价当时的自己？",
        ],
        "dimensions": ["self_protection", "value_shift", "failure_interpretation", "defense_pattern"],
    },
    "important_relationships": {
        "label": "重要关系",
        "opening": "谁对你影响最大？他/她是什么样的人？",
        "questions": [
            "你最信任的人通常具备什么特质？",
            "你最难接受别人怎么对你？",
            "你在亲密关系里最在意什么？",
            "有没有一段关系明显改变了你理解人的方式？",
        ],
        "dimensions": ["trust_conditions", "relationship_needs", "disappointment_triggers", "intimacy_boundary"],
    },
    "self_narrative": {
        "label": "自我叙事",
        "opening": "你觉得别人对你最大的误解是什么？",
        "questions": [
            "如果让你用一句话描述自己，你会怎么说？",
            "你最不想被别人怎么看？",
            "你觉得自己最矛盾的地方是什么？",
            "你有没有一个别人不太容易看出来的部分？",
        ],
        "dimensions": ["self_image", "shame_points", "inner_conflict", "defensive_narrative"],
    },
    "conflict_boundaries": {
        "label": "冲突与边界",
        "opening": "被误解时，你通常会解释还是算了？",
        "questions": [
            "朋友越界提要求时，你会直接拒绝吗？",
            "你什么时候会真正生气？",
            "你会把不满当场说出来，还是事后消化？",
            "什么样的冒犯你可以忍，什么样的不行？",
        ],
        "dimensions": ["directness", "anger_threshold", "boundary_expression", "tolerance_pattern"],
    },
    "value_priority": {
        "label": "价值排序",
        "opening": "真诚和体面冲突时，你更偏向哪个？",
        "questions": [
            "忠诚和自我保护冲突时，你怎么选？",
            "稳定和自由冲突时，你更看重什么？",
            "你最讨厌哪类“看起来没错但你接受不了”的行为？",
            "如果讲真话会伤害关系，你会怎么处理？",
        ],
        "dimensions": ["value_priority", "moral_intuition", "non_negotiables", "decision_bias"],
    },
}


def make_prehistory_followup(question: str, answer: str) -> str:
    stripped = answer.strip()
    if stripped in {"?", "？", "??", "？？"}:
        return ""
    if any(word in stripped for word in ["不知道你在说什么", "没懂", "什么意思", "不明白"]):
        return ""
    if any(word in stripped for word in ["不想说", "不方便", "跳过"]):
        return ""
    if "回避冲突" in answer or "凑热闹" in answer:
        return "这个区分有意思：和自己有关时回避，不相关时反而会围观。你觉得这是怕麻烦、怕被卷进去，还是单纯觉得旁观更安全？"
    if "失望" in answer:
        return "你说更怕别人失望。这个“别人”通常是家人、老师这类权威，还是所有你在意的人？"
    if any(word in answer for word in ["权威", "家长", "长辈", "父母", "规则"]):
        return "这种大家长结构里，你更习惯服从、绕开，还是表面听着但心里保留自己的判断？"
    if any(word in answer for word in ["辈分", "角色", "位置"]):
        return "你说的这个角色，是单纯的家庭位置，还是也带着一种话语权或责任分配的感觉？"
    if any(word in answer for word in ["被夸", "被批评", "标签", "评价"]):
        return "这些早期评价好像留下来了。你现在更认同哪些，哪些已经不太认同？"
    if any(word in answer for word in ["生气", "愤怒", "难受", "委屈"]):
        return "你当时通常会把这种情绪说出来，还是先自己消化？"
    if any(word in answer for word in ["算了", "没必要", "懒得"]):
        return "你说“算了/没必要”的时候，更多是不在乎，还是觉得争了也没价值？"
    if len(answer) <= 8:
        return ""
    return ""


@dataclass
class PrehistoryMessage:
    session_id: str
    timestamp: str
    role: str
    topic: str
    text: str

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class PrehistoryCorrection:
    id: str
    timestamp: str
    session_id: str
    target: str
    target_type: str
    target_key: str
    old_claim: str
    new_claim: str
    reason: str

    def to_dict(self) -> dict:
        return asdict(self)


class PrehistoryStore:
    def __init__(self, data_dir: str = "./data"):
        self.data_dir = Path(data_dir)
        self.prehistory_dir = self.data_dir / "prehistory"
        self.prehistory_dir.mkdir(parents=True, exist_ok=True)

    def create_session_id(self, topic: str) -> str:
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        return f"prehistory_{stamp}_{topic}"

    def session_path(self, session_id: str, topic: str) -> Path:
        return self.prehistory_dir / f"session_{session_id}.jsonl"

    def draft_path(self, session_id: str, topic: str) -> Path:
        return self.prehistory_dir / f"profile_draft_{session_id}.json"

    @property
    def corrections_path(self) -> Path:
        return self.prehistory_dir / "corrections.jsonl"

    @property
    def profile_path(self) -> Path:
        return self.prehistory_dir / "prehistory_profile.json"

    def append_message(self, message: PrehistoryMessage):
        path = self.session_path(message.session_id, message.topic)
        with open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps(message.to_dict(), ensure_ascii=False) + "\n")

    def load_session(self, path: Path) -> list[PrehistoryMessage]:
        messages: list[PrehistoryMessage] = []
        if not path.exists():
            return messages
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    messages.append(PrehistoryMessage(**json.loads(line)))
                except (json.JSONDecodeError, TypeError):
                    continue
        return messages

    def save_draft(self, draft: dict):
        path = self.draft_path(draft["session_id"], draft["topic"])
        with open(path, "w", encoding="utf-8") as f:
            json.dump(draft, f, ensure_ascii=False, indent=2)

    def load_draft(self, path: Path) -> dict:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)

    def list_drafts(self) -> list[Path]:
        return sorted(self.prehistory_dir.glob("profile_draft_*.json"))

    def list_sessions(self) -> list[Path]:
        return sorted(self.prehistory_dir.glob("session_*.jsonl"))

    def append_correction(self, correction: PrehistoryCorrection):
        with open(self.corrections_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(correction.to_dict(), ensure_ascii=False) + "\n")

    def load_corrections(self) -> list[PrehistoryCorrection]:
        corrections: list[PrehistoryCorrection] = []
        if not self.corrections_path.exists():
            return corrections
        with open(self.corrections_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    corrections.append(PrehistoryCorrection(**json.loads(line)))
                except (json.JSONDecodeError, TypeError):
                    continue
        return corrections

    def save_profile(self, profile: dict):
        with open(self.profile_path, "w", encoding="utf-8") as f:
            json.dump(profile, f, ensure_ascii=False, indent=2)


class PrehistoryAnalyzer:
    """Rule-based first pass analyzer.

    This intentionally avoids pretending to do clinical diagnosis. It creates
    evidence-backed drafts that users can correct.
    """

    VALUE_KEYWORDS = {
        "自主性": ["自由", "自主", "自己决定", "不喜欢被安排", "控制"],
        "真诚": ["真诚", "坦白", "实话", "诚实", "不装"],
        "稳定": ["稳定", "安全", "确定", "风险"],
        "忠诚": ["忠诚", "背叛", "站队", "信任"],
        "体面": ["体面", "面子", "尴尬", "难看"],
        "效率": ["效率", "浪费时间", "没必要", "成本"],
        "认可": ["失望", "认可", "夸", "批评"],
        "秩序": ["规则", "大家长", "服从"],
    }

    PATTERN_KEYWORDS = {
        "conflict_style": {
            "自我相关冲突倾向回避": ["回避冲突", "避免冲突", "躲冲突"],
            "先观察再表达": ["先看", "观察", "确认", "看情况"],
            "倾向直接表达": ["直接说", "当场", "摊开", "明说"],
            "倾向回避无意义争执": ["算了", "没必要", "懒得", "不想吵"],
        },
        "observer_position": {
            "对非自身冲突更愿意旁观": ["凑热闹", "围观", "看热闹"],
        },
        "approval_sensitivity": {
            "对让他人失望较敏感": ["怕人失望", "怕别人失望", "让别人失望", "失望"],
        },
        "family_hierarchy": {
            "成长环境存在明确家长权威": ["权威", "家长", "长辈", "父母", "规则"],
        },
        "family_role": {
            "自我定位与家庭角色或位置有关": ["辈分", "角色", "位置"],
        },
        "internalized_labels": {
            "早期评价标签被内化": ["被夸", "被批评", "标签", "评价"],
        },
        "boundary_expression": {
            "边界感较强": ["越界", "底线", "不能接受", "拒绝"],
            "拒绝时会保留余地": ["委婉", "找理由", "不好意思", "看情况"],
        },
        "self_narrative": {
            "在意被误解": ["误解", "不理解", "被看成", "别人以为"],
            "存在内在矛盾感": ["矛盾", "一方面", "另一方面", "但是"],
        },
        "emotional_pattern": {
            "情绪倾向内化": ["沉默", "憋着", "自己消化", "不说"],
            "情绪会转化为行动": ["去做", "解决", "处理", "改变"],
        },
    }

    def build_draft(self, session_id: str, topic: str, messages: list[PrehistoryMessage]) -> dict:
        user_texts = [m.text for m in messages if m.role == "user"]
        joined = "\n".join(user_texts)

        return {
            "session_id": session_id,
            "timestamp": MemoryRecord.now_iso(),
            "topic": topic,
            "observed_patterns": self._extract_patterns(joined),
            "value_signals": self._extract_values(joined),
            "sensitive_zones": self._detect_sensitive_zones(topic, user_texts),
            "uncertainties": self._build_uncertainties(topic),
            "followup_questions": self._build_followups(topic, joined),
        }

    def _extract_patterns(self, text: str) -> list[dict]:
        patterns: list[dict] = []
        for dimension, candidates in self.PATTERN_KEYWORDS.items():
            for pattern, keywords in candidates.items():
                evidence = self._matching_evidence(text, keywords)
                if evidence:
                    patterns.append(
                        {
                            "pattern": pattern,
                            "dimension": dimension,
                            "confidence": "low" if len(evidence) == 1 else "medium",
                            "evidence": evidence[:3],
                            "notes": "规则初筛结论，需要用户纠偏或后续访谈验证。",
                        }
                    )
        if not patterns and text.strip():
            patterns.append(
                {
                    "pattern": "已有前史叙述，但暂未提取出稳定模式",
                    "dimension": "unknown",
                    "confidence": "low",
                    "evidence": [text.strip()[:120]],
                    "notes": "需要更多追问，不应过早下结论。",
                }
            )
        return patterns

    def _extract_values(self, text: str) -> list[dict]:
        values: list[dict] = []
        for value, keywords in self.VALUE_KEYWORDS.items():
            evidence = self._matching_evidence(text, keywords)
            if evidence:
                values.append(
                    {
                        "value": value,
                        "importance": "medium" if len(evidence) == 1 else "high",
                        "evidence": evidence[0],
                    }
                )
        return values

    def _detect_sensitive_zones(self, topic: str, user_texts: list[str]) -> list[dict]:
        zones = []
        confusion_answers = [text for text in user_texts if self._is_confusion_answer(text)]
        if confusion_answers:
            zones.append(
                {
                    "topic": TOPICS.get(topic, {}).get("label", topic),
                    "signal": "用户多次表示没听懂或用问号回应，说明问题表达不清或追问没有接住上下文。",
                    "handling": "后续应先换一种更具体的问法，不要继续抽象追问，也不要把问号解读成用户低投入。",
                }
            )

        short_answers = [
            text for text in user_texts
            if 0 < len(text.strip()) <= 8
            and not self._is_confusion_answer(text)
            and text.strip() not in {"[跳过]", "[空回答]"}
        ]
        if len(short_answers) >= 2:
            zones.append(
                {
                    "topic": TOPICS.get(topic, {}).get("label", topic),
                    "signal": "多次短回答，可能表示问题过抽象、场景不够具体，或该主题暂时缺少可展开材料。",
                    "handling": "后续用具体场景追问，不要要求用户凭空补充感受。",
                }
            )
        return zones

    def _build_uncertainties(self, topic: str) -> list[str]:
        label = TOPICS.get(topic, {}).get("label", topic)
        return [f"关于“{label}”的访谈样本仍少，当前结论只能作为草稿。"]

    def _build_followups(self, topic: str, text: str) -> list[str]:
        followups: list[str] = []
        if "回避冲突" in text or "凑热闹" in text:
            followups.append("你说自己相关的冲突会回避，但不相关的冲突会凑热闹：这个差别来自怕麻烦、怕被卷进去，还是旁观时更有安全感？")
        if "失望" in text:
            followups.append("你更怕别人失望时，这个“别人”主要是家人/权威，还是所有你在意的人？")
        if any(word in text for word in ["权威", "家长", "长辈", "父母", "规则"]):
            followups.append("大家长结构对你的影响更像是让你习惯服从，还是让你学会表面听从、心里保留判断？")
        if any(word in text for word in ["辈分", "角色", "位置"]):
            followups.append("你说的家庭角色只是位置描述，还是也包含话语权、责任或被安排的感觉？")
        if any(word in text for word in ["被夸", "被批评", "标签", "评价"]):
            followups.append("这些早期评价标签，现在分别怎样影响你评价自己？")

        topic_info = TOPICS.get(topic, {})
        questions = topic_info.get("questions", [])
        for question in questions:
            if question not in followups:
                followups.append(question)
        return followups[:5]

    def _matching_evidence(self, text: str, keywords: list[str]) -> list[str]:
        evidence = []
        for line in [item.strip() for item in text.splitlines() if item.strip()]:
            if any(keyword in line for keyword in keywords):
                evidence.append(line[:160])
        return evidence

    def _is_confusion_answer(self, text: str) -> bool:
        stripped = text.strip()
        if stripped in {"?", "？", "??", "？？"}:
            return True
        return any(marker in stripped for marker in ["不知道你在说什么", "没懂", "什么意思", "不明白"])


class PrehistoryProfileBuilder:
    def build(self, drafts: list[dict], corrections: list[PrehistoryCorrection]) -> dict:
        corrected_drafts = self._apply_corrections(drafts, corrections)
        covered_topics = sorted({draft.get("topic", "") for draft in drafts if draft.get("topic")})
        core_patterns = []
        value_map: dict[str, dict[str, Any]] = {}
        sensitive_zones = []
        uncertainties = []
        evidence_index = []

        for draft in corrected_drafts:
            for pattern in draft.get("observed_patterns", []):
                core_patterns.append(
                    {
                        "topic": draft.get("topic"),
                        **pattern,
                        "source_session": draft.get("session_id"),
                    }
                )
                for evidence in pattern.get("evidence", []):
                    evidence_index.append(
                        {
                            "session_id": draft.get("session_id"),
                            "topic": draft.get("topic"),
                            "evidence": evidence,
                        }
                    )

            for signal in draft.get("value_signals", []):
                value = signal.get("value")
                if not value:
                    continue
                value_map.setdefault(value, {"signals": [], "current_importance": signal.get("importance")})
                value_map[value]["signals"].append(
                    {
                        "topic": draft.get("topic"),
                        "importance": signal.get("importance"),
                        "evidence": signal.get("evidence"),
                        "source_session": draft.get("session_id"),
                    }
                )

            sensitive_zones.extend(draft.get("sensitive_zones", []))
            uncertainties.extend(draft.get("uncertainties", []))

        return {
            "version": 1,
            "updated_at": MemoryRecord.now_iso(),
            "covered_topics": covered_topics,
            "core_patterns": core_patterns,
            "value_map": value_map,
            "relationship_model": {},
            "conflict_model": self._build_conflict_model(core_patterns),
            "self_narrative": self._build_self_narrative(core_patterns),
            "sensitive_zones": sensitive_zones,
            "uncertainties": uncertainties,
            "corrections": [correction.to_dict() for correction in corrections],
            "evidence_index": evidence_index,
        }

    def _apply_corrections(self, drafts: list[dict], corrections: list[PrehistoryCorrection]) -> list[dict]:
        corrected_drafts = [json.loads(json.dumps(draft, ensure_ascii=False)) for draft in drafts]
        draft_map = {draft.get("session_id"): draft for draft in corrected_drafts if draft.get("session_id")}

        # Later corrections should win for the same target.
        for correction in sorted(corrections, key=lambda item: item.timestamp):
            draft = draft_map.get(correction.session_id)
            if not draft:
                continue

            if correction.target_type == "observed_pattern":
                self._apply_pattern_correction(draft, correction)
            elif correction.target_type == "value_signal":
                self._apply_value_correction(draft, correction)

        return corrected_drafts

    def _apply_pattern_correction(self, draft: dict, correction: PrehistoryCorrection) -> None:
        patterns = draft.get("observed_patterns", [])
        for pattern in patterns:
            if pattern.get("pattern") != correction.target_key:
                continue
            pattern["original_pattern"] = pattern.get("pattern")
            pattern["pattern"] = correction.new_claim
            pattern["confidence"] = "user_corrected"
            note = pattern.get("notes", "")
            correction_note = f"用户纠偏: {correction.reason}"
            pattern["notes"] = f"{note} {correction_note}".strip()
            pattern["corrected_by"] = correction.id
            return

    def _apply_value_correction(self, draft: dict, correction: PrehistoryCorrection) -> None:
        signals = draft.get("value_signals", [])
        for signal in signals:
            if signal.get("value") != correction.target_key:
                continue
            signal["original_value"] = signal.get("value")
            signal["value"] = correction.new_claim
            signal["importance"] = "user_corrected"
            signal["correction_reason"] = correction.reason
            signal["corrected_by"] = correction.id
            return

    def _build_conflict_model(self, core_patterns: list[dict]) -> dict:
        related = [
            pattern for pattern in core_patterns
            if pattern.get("dimension") in {"conflict_style", "boundary_expression"}
        ]
        return {"patterns": related, "notes": "由前史草稿汇总，仍需用户纠偏。"}

    def _build_self_narrative(self, core_patterns: list[dict]) -> dict:
        related = [
            pattern for pattern in core_patterns
            if pattern.get("dimension") == "self_narrative"
        ]
        return {"patterns": related, "notes": "由前史草稿汇总，仍需用户纠偏。"}


def generate_correction_id() -> str:
    return f"prehist_corr_{uuid.uuid4().hex[:12]}"
