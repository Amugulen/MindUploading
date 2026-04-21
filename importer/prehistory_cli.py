"""Interactive CLI for pre-history interviews."""

from __future__ import annotations

from pathlib import Path

from core.models import MemoryRecord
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


class PrehistoryCLI:
    def __init__(self, data_dir: str = "./data"):
        self.store = PrehistoryStore(data_dir)
        self.analyzer = PrehistoryAnalyzer()

    def run_interview(self):
        topic = self._choose_topic()
        if not topic:
            return

        topic_info = TOPICS[topic]
        session_id = self.store.create_session_id(topic)

        print(f"\n=== 前史访谈：{topic_info['label']} ===")
        print("输入 /done 结束访谈，输入 /skip 跳过当前问题。\n")

        questions = [topic_info["opening"], *topic_info["questions"]]
        asked = 0

        for question in questions:
            if asked >= 15:
                break
            self._append_assistant(session_id, topic, question)
            print(f"\nAI: {question}")
            answer = input("你: ").strip()

            if answer == "/done":
                break
            if answer == "/skip":
                self._append_user(session_id, topic, "[跳过]")
                asked += 1
                continue
            if not answer:
                self._append_user(session_id, topic, "[空回答]")
                asked += 1
                continue

            self._append_user(session_id, topic, answer)
            asked += 1

            followup = self._make_followup(question, answer)
            if followup and asked < 15:
                self._append_assistant(session_id, topic, followup)
                print(f"AI: {followup}")
                followup_answer = input("你: ").strip()
                if followup_answer == "/done":
                    break
                if followup_answer:
                    self._append_user(session_id, topic, followup_answer)
                    asked += 1

        session_path = self.store.session_path(session_id, topic)
        messages = self.store.load_session(session_path)
        draft = self.analyzer.build_draft(session_id, topic, messages)
        self.store.save_draft(draft)

        print("\n=== 本次侧写草稿 ===")
        self._print_draft(draft)
        print(f"\n原始记录已保存: {session_path}")
        print(f"侧写草稿已保存: {self.store.draft_path(session_id, topic)}")

    def run_correction(self):
        drafts = self.store.list_drafts()
        if not drafts:
            print("还没有前史侧写草稿。请先运行: py -3 main.py prehistory")
            return

        print("\n=== 选择要纠偏的侧写草稿 ===")
        for index, path in enumerate(drafts, start=1):
            print(f"[{index}] {path.name}")
        choice = input("> ").strip()
        if not choice.isdigit() or not 1 <= int(choice) <= len(drafts):
            print("无效选择")
            return

        draft = self.store.load_draft(drafts[int(choice) - 1])
        self._print_draft(draft)

        target = input("\n要纠偏的目标（例如 observed_patterns[0]）: ").strip()
        old_claim = input("原结论/原说法: ").strip()
        new_claim = input("更准确的说法: ").strip()
        reason = input("原因（可选）: ").strip() or "用户纠偏"

        correction = PrehistoryCorrection(
            id=generate_correction_id(),
            timestamp=MemoryRecord.now_iso(),
            session_id=draft["session_id"],
            target=target,
            target_type="manual",
            target_key=target,
            old_claim=old_claim,
            new_claim=new_claim,
            reason=reason,
        )
        self.store.append_correction(correction)
        print(f"\n已保存纠偏: {correction.id}")
        print(f"位置: {self.store.corrections_path}")

    def build_profile(self):
        draft_paths = self.store.list_drafts()
        if not draft_paths:
            print("还没有侧写草稿，无法生成 prehistory_profile.json。")
            return

        drafts = [self.store.load_draft(path) for path in draft_paths]
        corrections = self.store.load_corrections()
        profile = PrehistoryProfileBuilder().build(drafts, corrections)
        self.store.save_profile(profile)

        print("\n=== 前史底稿已生成 ===")
        print(f"位置: {self.store.profile_path}")
        print(f"覆盖主题: {', '.join(profile['covered_topics']) or '无'}")
        print(f"核心模式数: {len(profile['core_patterns'])}")
        print(f"价值信号数: {len(profile['value_map'])}")
        print(f"纠偏记录数: {len(profile['corrections'])}")

    def reanalyze_session(self):
        sessions = self.store.list_sessions()
        if not sessions:
            print("还没有前史访谈记录。请先运行: py -3 main.py prehistory")
            return

        print("\n=== 选择要重新分析的访谈记录 ===")
        for index, path in enumerate(sessions, start=1):
            print(f"[{index}] {path.name}")
        print("[Enter] 默认选择最新一条")

        choice = input("> ").strip()
        if not choice:
            session_path = sessions[-1]
        elif choice.isdigit() and 1 <= int(choice) <= len(sessions):
            session_path = sessions[int(choice) - 1]
        else:
            print("无效选择")
            return

        messages = self.store.load_session(session_path)
        if not messages:
            print("访谈记录为空或无法读取。")
            return

        session_id = messages[0].session_id
        topic = messages[0].topic
        draft = self.analyzer.build_draft(session_id, topic, messages)
        self.store.save_draft(draft)

        print("\n=== 已重新生成侧写草稿 ===")
        self._print_draft(draft)
        print(f"\n访谈记录: {session_path}")
        print(f"侧写草稿: {self.store.draft_path(session_id, topic)}")

    def _choose_topic(self) -> str:
        print("\n=== 选择前史访谈主题 ===")
        topics = list(TOPICS.items())
        for index, (_, info) in enumerate(topics, start=1):
            print(f"[{index}] {info['label']}")
        print("[q] 退出")

        choice = input("> ").strip()
        if choice.lower() == "q":
            return ""
        if not choice.isdigit() or not 1 <= int(choice) <= len(topics):
            print("无效选择")
            return ""
        return topics[int(choice) - 1][0]

    def _append_assistant(self, session_id: str, topic: str, text: str):
        self.store.append_message(
            PrehistoryMessage(
                session_id=session_id,
                timestamp=MemoryRecord.now_iso(),
                role="assistant",
                topic=topic,
                text=text,
            )
        )

    def _append_user(self, session_id: str, topic: str, text: str):
        self.store.append_message(
            PrehistoryMessage(
                session_id=session_id,
                timestamp=MemoryRecord.now_iso(),
                role="user",
                topic=topic,
                text=text,
            )
        )

    def _make_followup(self, question: str, answer: str) -> str:
        return make_prehistory_followup(question, answer)

    def _print_draft(self, draft: dict):
        print(f"session_id: {draft.get('session_id')}")
        print(f"topic: {draft.get('topic')}")

        print("\n观察到的模式:")
        patterns = draft.get("observed_patterns", [])
        if not patterns:
            print("  （暂无）")
        for index, pattern in enumerate(patterns):
            print(f"  [{index}] {pattern.get('pattern')} ({pattern.get('dimension')}, {pattern.get('confidence')})")
            for evidence in pattern.get("evidence", []):
                print(f"      证据: {evidence}")
            if pattern.get("notes"):
                print(f"      备注: {pattern.get('notes')}")

        print("\n价值信号:")
        values = draft.get("value_signals", [])
        if not values:
            print("  （暂无）")
        for value in values:
            print(f"  - {value.get('value')} ({value.get('importance')}): {value.get('evidence')}")

        print("\n不确定点:")
        for item in draft.get("uncertainties", []):
            print(f"  - {item}")

        print("\n后续问题:")
        for item in draft.get("followup_questions", []):
            print(f"  - {item}")
