# MemorySave - 去重引擎

from core.storage import MemoryStorage


class DeduplicationEngine:
    """记忆去重引擎

    基于记录 ID 进行精确去重：
    - 微信消息: wx_{msg_svr_id} — 微信服务器消息ID天然唯一
    - 手动导入: manual_{uuid} — 生成时即唯一
    - 读书记忆: book_{uuid} — 生成时即唯一

    去重在 Storage.save_record() 层面已经实现（写入前检查 ID 是否存在），
    本模块提供批量去重和数据清理能力。
    """

    def __init__(self, storage: MemoryStorage):
        self.storage = storage

    def check_duplicates(self, records: list) -> dict:
        """检查记录列表中的重复情况，返回统计"""
        seen_ids = set()
        duplicates_in_batch = 0
        unique = []

        for record in records:
            if record.id in seen_ids:
                duplicates_in_batch += 1
            else:
                seen_ids.add(record.id)
                unique.append(record)

        return {
            "total": len(records),
            "unique_in_batch": len(unique),
            "duplicates_in_batch": duplicates_in_batch,
            "unique_records": unique,
        }
