# MemorySave - 微信聊天记录采集器
# 基于 pywxdump 解析微信 PC 客户端本地数据库

import os
import shutil
from datetime import datetime
from pathlib import Path
from typing import Optional

from core.models import (
    MemoryRecord,
    WeChatContent,
    MemorySource,
    MemoryType,
    WeChatMsgType,
    CST,
)
from core.storage import MemoryStorage


# 微信消息类型映射 (微信内部 type → 我们的类型)
WX_TYPE_MAP = {
    1: WeChatMsgType.TEXT,
    3: WeChatMsgType.IMAGE,
    34: WeChatMsgType.VOICE,
    43: WeChatMsgType.VIDEO,
    47: WeChatMsgType.EMOJI,
    49: WeChatMsgType.LINK,      # 包括文件、链接、小程序等
    10000: WeChatMsgType.SYSTEM,  # 系统消息
}


class WeChatCollector:
    """微信聊天记录采集器

    工作流程:
    1. 定位微信 PC 端数据库文件
    2. 通过 pywxdump 解密并读取消息
    3. 按上次采集位置，仅提取新消息
    4. 转换为统一 MemoryRecord 格式
    5. 去重后写入存储
    6. 更新采集器状态
    """

    def __init__(self, storage: MemoryStorage, config: dict):
        self.storage = storage
        self.config = config.get("collector", {}).get("wechat", {})
        self.include_groups = self.config.get("include_groups", True)
        self.exclude_chats = set(self.config.get("exclude_chats", []))

    def collect(self, mode: str = "auto") -> dict:
        """执行一次采集，返回统计信息。

        mode:
        - auto: 优先 pywxdump 自动读取，失败时返回错误
        - direct: 直接读取 config 中指定的数据库文件或目录
        """
        print("[微信采集] 开始采集...")

        # 加载上次采集状态
        state = self.storage.load_collector_state()
        wechat_state = state.get("wechat", {})
        last_msg_time = wechat_state.get("last_msg_time")

        # 获取新消息
        try:
            if mode == "direct":
                raw_messages = self._fetch_direct(last_msg_time)
            else:
                raw_messages = self._fetch_messages(last_msg_time)
        except Exception as e:
            print(f"[微信采集] 获取消息失败: {e}")
            return {"error": str(e)}

        if not raw_messages:
            print("[微信采集] 没有新消息")
            state["wechat"]["last_run"] = MemoryRecord.now_iso()
            self.storage.save_collector_state(state)
            return {"saved": 0, "duplicated": 0, "total_fetched": 0}

        # 转换为 MemoryRecord
        records = []
        latest_time = last_msg_time
        for msg in raw_messages:
            record = self._convert_message(msg)
            if record:
                records.append(record)
                if latest_time is None or record.timestamp > latest_time:
                    latest_time = record.timestamp

        # 保存
        result = self.storage.save_records(records)
        result["total_fetched"] = len(raw_messages)

        # 更新状态
        state["wechat"]["last_msg_time"] = latest_time
        state["wechat"]["last_run"] = MemoryRecord.now_iso()
        self.storage.save_collector_state(state)

        print(
            f"[微信采集] 完成: 获取 {result['total_fetched']} 条, "
            f"保存 {result['saved']} 条, 重复 {result['duplicated']} 条"
        )
        return result

    def collect_from_path(
        self,
        db_path: str,
        include_groups: Optional[bool] = None,
        exclude_chats: Optional[list[str]] = None,
    ) -> dict:
        """从指定数据库文件或目录直接导入。"""
        self.config["db_path"] = db_path
        if include_groups is not None:
            self.include_groups = include_groups
        if exclude_chats is not None:
            self.exclude_chats = set(exclude_chats)
        return self.collect(mode="direct")

    def _fetch_messages(self, since: Optional[str] = None) -> list[dict]:
        """从微信数据库获取消息

        使用 pywxdump 库解密和读取微信数据库。
        如果 pywxdump 不可用，回退到手动数据库操作。
        """
        try:
            return self._fetch_via_pywxdump(since)
        except ImportError:
            print("[微信采集] pywxdump 未安装，尝试直接数据库读取...")
            return self._fetch_direct(since)

    def _fetch_via_pywxdump(self, since: Optional[str] = None) -> list[dict]:
        """通过 pywxdump 获取消息。

        兼容 pywxdump 3.x：读取当前运行中的微信账号信息，解密并合并 MSG 数据库，
        然后按普通 SQLite 方式读取消息。
        """
        from pywxdump import decrypt_merge

        wx_info = self._get_live_wechat_info()
        if not wx_info:
            raise RuntimeError("未检测到可用的微信客户端。请先打开并登录微信 PC 版后再点自动导入。")

        info = wx_info[0]
        wx_dir = info.get("wx_dir", "")
        key = self.config.get("decrypt_key") or info.get("key", "")

        if not wx_dir or not key:
            version = info.get("version", "unknown")
            raise RuntimeError(
                f"已检测到微信进程，但当前版本暂时无法自动获取解密信息。"
                f"当前版本: {version}。建议先运行“导入诊断”，"
                f"或者改用“从路径导入”并选择已解密数据库。"
            )

        merge_root = self.state_temp_dir
        merge_root.mkdir(parents=True, exist_ok=True)
        merge_dir = merge_root / f"wechat_merge_{datetime.now(CST).strftime('%Y%m%d_%H%M%S')}"
        merge_dir.mkdir(parents=True, exist_ok=True)

        try:
            ok, merged_db_path = decrypt_merge(
                wx_path=wx_dir,
                key=key,
                outpath=str(merge_dir),
                db_type=["MSG"],
            )
            if not ok or not merged_db_path:
                raise RuntimeError(f"pywxdump 解密/合并失败: {merged_db_path}")

            return self._read_sqlite_messages(str(merged_db_path), since)
        finally:
            shutil.rmtree(merge_dir, ignore_errors=True)

    def _fetch_direct(self, since: Optional[str] = None) -> list[dict]:
        """直接读取已解密的数据库（备用方案）

        如果用户已经手动解密了微信数据库，可以直接读取。
        需要在 config.yaml 中指定 db_path 为解密后的数据库路径。
        """
        raw_path = self.config.get("db_path", "")
        db_path = self._resolve_direct_db_path(raw_path)
        if not db_path:
            raise RuntimeError(
                "自动导入需要安装 pywxdump；你可以双击项目目录里的 install_wechat_import.bat "
                "完成安装。若暂时不装，也可以在 GUI 里选择已解密的微信数据库文件或目录再导入。"
            )
        return self._read_sqlite_messages(db_path, since)

    def _read_sqlite_messages(self, db_path: str, since: Optional[str] = None) -> list[dict]:
        import sqlite3

        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        query = "SELECT * FROM MSG"
        params = []
        if since:
            since_dt = datetime.fromisoformat(since)
            since_ts = int(since_dt.timestamp())
            query += " WHERE CreateTime > ?"
            params.append(since_ts)
        query += " ORDER BY CreateTime ASC"

        cursor.execute(query, params)
        messages = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return messages

    def _resolve_direct_db_path(self, raw_path: str) -> str:
        """将用户提供的文件或目录解析成可读取的数据库文件路径。"""
        if not raw_path:
            return ""

        path = Path(raw_path).expanduser()
        if not path.exists():
            raise RuntimeError(f"指定路径不存在: {raw_path}")

        if path.is_file():
            if self._has_msg_table(path):
                return str(path)
            if self._looks_like_wechat_message_db(path):
                raise RuntimeError(
                    f"已找到微信消息数据库文件，但它仍是加密状态，当前无法直接导入：{path}\n"
                    "请提供已解密的数据库，或使用支持该微信版本的解密方案后再导入。"
                )
            raise RuntimeError(f"指定文件不是可读取的微信消息数据库: {path}")

        if path.is_dir():
            candidates = self._find_candidate_dbs(path)
            if candidates:
                return str(candidates[0])
            encrypted_candidates = self._find_encrypted_candidate_dbs(path)
            if encrypted_candidates:
                first_path = encrypted_candidates[0]
                raise RuntimeError(
                    "目录里找到了微信消息数据库文件，但它们目前是加密的，不能直接导入。\n"
                    f"例如: {first_path}\n"
                    "请提供已解密的数据库文件/目录，或者先完成解密后再使用“从路径导入”。"
                )
            raise RuntimeError(f"目录中未找到包含 MSG 表的数据库文件: {path}")

        raise RuntimeError(f"不支持的路径类型: {raw_path}")

    def _find_candidate_dbs(self, root: Path) -> list[Path]:
        """在目录中递归查找可读取的微信消息数据库。"""
        candidates: list[Path] = []
        preferred_names = ("MicroMsg.db", "MSG.db", "MSG0.db", "MSG1.db")

        for name in preferred_names:
            for file_path in root.rglob(name):
                if file_path.is_file() and self._has_msg_table(file_path):
                    candidates.append(file_path)

        if candidates:
            return sorted(candidates)

        for file_path in root.rglob("*.db"):
            if file_path.is_file() and self._has_msg_table(file_path):
                candidates.append(file_path)

        return sorted(candidates)

    def _find_encrypted_candidate_dbs(self, root: Path) -> list[Path]:
        candidates: list[Path] = []
        for file_path in root.rglob("*.db"):
            if file_path.is_file() and self._looks_like_wechat_message_db(file_path):
                if not self._has_msg_table(file_path):
                    candidates.append(file_path)
        return sorted(candidates)

    def _has_msg_table(self, db_path: Path) -> bool:
        """快速判断数据库中是否存在 MSG 表。"""
        import sqlite3

        try:
            conn = sqlite3.connect(str(db_path))
            cursor = conn.cursor()
            cursor.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='MSG'"
            )
            row = cursor.fetchone()
            conn.close()
            return row is not None
        except sqlite3.Error:
            return False

    def _looks_like_wechat_message_db(self, db_path: Path) -> bool:
        name = db_path.name.lower()
        return name.startswith("msg") or name == "micromsg.db"

    @property
    def state_temp_dir(self) -> Path:
        return self.storage.state_dir / "wechat_tmp"

    def _get_live_wechat_info(self) -> list[dict]:
        """兼容 WeChat.exe / Weixin.exe 的运行中账号信息检测。"""
        try:
            from pywxdump import get_wx_info

            wx_info = get_wx_info()
            if wx_info:
                return wx_info
        except Exception:
            pass

        try:
            import psutil
            from pywxdump.wx_core.wx_info import get_info_details
        except Exception:
            return []

        live_profiles = []
        for process in psutil.process_iter(["pid", "name"]):
            name = (process.info.get("name") or "").lower()
            if name not in {"wechat.exe", "weixin.exe"}:
                continue
            info = get_info_details(process.info["pid"], {})
            if info:
                info["process_name"] = process.info.get("name")
                live_profiles.append(info)
        return live_profiles

    def _convert_message(self, msg: dict) -> Optional[MemoryRecord]:
        """将微信原始消息转换为 MemoryRecord"""
        # 提取基本字段
        msg_svr_id = msg.get("MsgSvrID") or msg.get("msgSvrId") or msg.get("id", "")
        create_time = msg.get("CreateTime") or msg.get("createTime", 0)
        wx_type = msg.get("Type") or msg.get("type", 1)
        content_text = msg.get("StrContent") or msg.get("content", "")
        talker = msg.get("StrTalker") or msg.get("talker", "")
        is_sender = msg.get("IsSender") or msg.get("isSender", 0)
        sender_name = msg.get("SenderName") or msg.get("senderName", "")

        # 跳过系统消息
        if wx_type == 10000:
            return None

        # 检查排除列表
        if talker in self.exclude_chats:
            return None

        # 判断群聊
        is_group = talker.endswith("@chatroom")
        if is_group and not self.include_groups:
            return None

        # 构建时间戳
        if isinstance(create_time, (int, float)):
            timestamp = datetime.fromtimestamp(create_time, tz=CST).isoformat()
        else:
            timestamp = str(create_time)

        # 消息类型
        msg_type = WX_TYPE_MAP.get(wx_type, WeChatMsgType.TEXT)

        # 聊天名称（群聊用群名，私聊用联系人名）
        chat_name = msg.get("NickName") or msg.get("nickName") or talker

        # 构建内容
        wechat_content = WeChatContent(
            chat_type="group" if is_group else "private",
            chat_name=chat_name,
            chat_id=talker,
            direction="sent" if is_sender else "received",
            sender_name=sender_name if sender_name else ("我" if is_sender else chat_name),
            msg_type=msg_type.value,
            text=content_text,
        )

        # 参与者
        participants = ["我"]
        if not is_group:
            participants.append(chat_name)

        record = MemoryRecord(
            id=f"wx_{msg_svr_id}",
            timestamp=timestamp,
            collected_at=MemoryRecord.now_iso(),
            source=MemorySource.WECHAT.value,
            type=MemoryType.CONVERSATION.value,
            content=wechat_content.to_dict(),
            metadata={
                "participants": participants,
                "context": "group_chat" if is_group else "private_chat",
            },
            tags=[],
        )
        return record
