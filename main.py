# MemorySave - 主入口

import sys
from pathlib import Path

from core.storage import MemoryStorage
from core.timeline import Timeline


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


def print_help():
    print("""
MemorySave - 个人记忆保留系统

用法:
  python main.py <命令>

命令:
  collect          立即执行一次微信采集
  schedule         启动定时采集调度器（后台运行）
  import           手动导入记忆（交互式）
  timeline [N]     查看最近 N 条记忆时间线（默认50）
  stats            查看记忆统计
  gui              启动桌面图形界面
  prehistory       开始一次前史访谈
  prehistory-correct
                   纠偏最近的前史侧写
  prehistory-reanalyze
                   重新分析已有前史访谈记录
  prehistory-build-profile
                   汇总生成前史底稿
  help             显示此帮助
""")


def main():
    config = load_config()
    data_dir = config.get("storage", {}).get("data_dir", "./data")
    storage = MemoryStorage(data_dir)

    if len(sys.argv) < 2:
        print_help()
        return

    command = sys.argv[1]

    if command == "collect":
        from collector.scheduler import CollectorScheduler
        scheduler = CollectorScheduler(storage, config)
        result = scheduler.run_once()
        print(f"\n采集结果: {result}")

    elif command == "schedule":
        from collector.scheduler import CollectorScheduler
        scheduler = CollectorScheduler(storage, config)
        scheduler.start()

    elif command == "import":
        from importer.cli import ManualImporter
        importer = ManualImporter(storage)
        importer.run()

    elif command == "timeline":
        limit = int(sys.argv[2]) if len(sys.argv) > 2 else 50
        timeline = Timeline(storage)
        records = timeline.get_recent(limit)
        print(timeline.format_timeline(records))

    elif command == "stats":
        stats = storage.get_stats()
        print("\n=== 记忆统计 ===")
        print(f"总记录数: {stats['total_records']}")
        if stats["date_range"]["from"]:
            print(f"时间范围: {stats['date_range']['from']} ~ {stats['date_range']['to']}")
        print("\n按来源:")
        for source, info in stats["sources"].items():
            print(f"  {source}: {info['count']} 条, {info['days']} 天")

    elif command == "gui":
        from gui import launch_gui
        launch_gui()

    elif command == "prehistory":
        from importer.prehistory_cli import PrehistoryCLI
        PrehistoryCLI(data_dir).run_interview()

    elif command == "prehistory-correct":
        from importer.prehistory_cli import PrehistoryCLI
        PrehistoryCLI(data_dir).run_correction()

    elif command == "prehistory-reanalyze":
        from importer.prehistory_cli import PrehistoryCLI
        PrehistoryCLI(data_dir).reanalyze_session()

    elif command == "prehistory-build-profile":
        from importer.prehistory_cli import PrehistoryCLI
        PrehistoryCLI(data_dir).build_profile()

    elif command == "help":
        print_help()

    else:
        print(f"未知命令: {command}")
        print_help()


if __name__ == "__main__":
    main()
