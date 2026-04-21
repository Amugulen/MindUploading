# MemorySave - 定时采集调度器

import time
from datetime import datetime

import schedule

from core.models import CST
from core.storage import MemoryStorage
from collector.wechat_collector import WeChatCollector


class CollectorScheduler:
    """定时采集调度器

    支持按 config.yaml 中配置的时间自动运行采集任务。
    典型场景：每天凌晨 3:00 自动采集微信新消息。
    """

    def __init__(self, storage: MemoryStorage, config: dict):
        self.storage = storage
        self.config = config
        self.collectors = {}
        self._setup_collectors()

    def _setup_collectors(self):
        """初始化各个采集器"""
        wechat_config = self.config.get("collector", {}).get("wechat", {})
        if wechat_config.get("enabled", False):
            self.collectors["wechat"] = WeChatCollector(self.storage, self.config)

    def run_once(self, collector_name: str = None):
        """立即执行一次采集"""
        if collector_name:
            if collector_name in self.collectors:
                return self.collectors[collector_name].collect()
            else:
                print(f"[调度] 未找到采集器: {collector_name}")
                return {"error": f"未找到采集器: {collector_name}"}

        # 运行所有采集器
        results = {}
        for name, collector in self.collectors.items():
            print(f"[调度] 运行采集器: {name}")
            results[name] = collector.collect()
        return results

    def start(self):
        """启动定时调度（阻塞运行）"""
        wechat_config = self.config.get("collector", {}).get("wechat", {})
        if wechat_config.get("enabled", False):
            schedule_time = wechat_config.get("schedule", "03:00")
            schedule.every().day.at(schedule_time).do(
                self._run_job, "wechat"
            )
            print(f"[调度] 微信采集已安排在每天 {schedule_time}")

        if not schedule.get_jobs():
            print("[调度] 没有已安排的任务")
            return

        print("[调度] 调度器启动，按 Ctrl+C 停止")
        try:
            while True:
                schedule.run_pending()
                time.sleep(60)  # 每分钟检查一次
        except KeyboardInterrupt:
            print("\n[调度] 已停止")

    def _run_job(self, collector_name: str):
        """执行定时任务"""
        now = datetime.now(CST).strftime("%Y-%m-%d %H:%M:%S")
        print(f"\n[调度] [{now}] 开始定时采集: {collector_name}")
        result = self.collectors[collector_name].collect()
        print(f"[调度] [{now}] 采集完成: {result}")
