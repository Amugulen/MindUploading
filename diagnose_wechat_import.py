"""Diagnose the local WeChat import environment."""

from __future__ import annotations

import platform
import sys
import traceback
from pathlib import Path


def print_header(title: str):
    print("=" * 72)
    print(title)
    print("=" * 72)


def print_check(label: str, ok: bool, detail: str):
    status = "OK" if ok else "FAIL"
    print(f"[{status}] {label}: {detail}")


def main() -> int:
    project_root = Path(__file__).resolve().parent
    venv_python = project_root / ".venv" / "Scripts" / "python.exe"

    print_header("MemorySave WeChat Import Diagnosis")
    print(f"Project: {project_root}")
    print(f"Python:  {sys.executable}")
    print(f"Version: {sys.version.split()[0]} ({platform.platform()})")
    print()

    print_check(".venv python", venv_python.exists(), str(venv_python))

    try:
        import pywxdump  # type: ignore

        version = getattr(pywxdump, "__version__", "unknown")
        print_check("pywxdump import", True, f"version={version}")
    except Exception as exc:  # pragma: no cover - diagnostic path
        print_check("pywxdump import", False, repr(exc))
        print()
        print("Next step:")
        print("1. Double-click install_wechat_import.bat")
        print("2. Run this diagnosis again")
        return 1

    try:
        import psutil  # type: ignore

        wechat_processes = []
        for process in psutil.process_iter(["name", "pid"]):
            name = (process.info.get("name") or "").lower()
            if name in {"wechat.exe", "weixin.exe", "wechatappex.exe"}:
                wechat_processes.append(f"{process.info.get('name')} (PID {process.info.get('pid')})")

        if wechat_processes:
            print_check("WeChat process", True, ", ".join(wechat_processes))
        else:
            print_check("WeChat process", False, "No running WeChat process detected")
    except Exception as exc:  # pragma: no cover - diagnostic path
        print_check("WeChat process", False, f"Unable to inspect processes: {exc!r}")

    print()

    try:
        from pywxdump import get_wx_db, get_wx_info  # type: ignore
        from pywxdump.wx_core.wx_info import get_info_details  # type: ignore

        wx_info = get_wx_info()
        if wx_info:
            print_check("pywxdump.get_wx_info()", True, f"detected {len(wx_info)} running WeChat profile(s)")
            for index, item in enumerate(wx_info[:3], start=1):
                wxid = item.get("wxid", "")
                account = item.get("account", "")
                mobile = item.get("mobile", "")
                wx_dir = item.get("wx_dir", "")
                print(f"  Profile {index}: wxid={wxid} account={account} mobile={mobile}")
                print(f"             wx_dir={wx_dir}")
        else:
            print_check(
                "pywxdump.get_wx_info()",
                False,
                "No running WeChat profile detected. WeChat may not be logged in.",
            )
            try:
                import psutil  # type: ignore

                weixin_profiles = []
                for process in psutil.process_iter(["pid", "name"]):
                    name = (process.info.get("name") or "").lower()
                    if name == "weixin.exe":
                        detail = get_info_details(process.info["pid"], {})
                        detail["process_name"] = process.info.get("name")
                        weixin_profiles.append(detail)

                if weixin_profiles:
                    print_check(
                        "Weixin.exe compatibility",
                        False,
                        "Detected running Weixin.exe, but pywxdump could not extract a live profile for auto import.",
                    )
                    for index, item in enumerate(weixin_profiles[:3], start=1):
                        print(
                            f"  Weixin {index}: version={item.get('version')} "
                            f"wx_dir={item.get('wx_dir')} key={'yes' if item.get('key') else 'no'}"
                        )
            except Exception:
                pass

        wx_db_list = get_wx_db(db_types=["MSG"])
        if wx_db_list:
            print_check("pywxdump.get_wx_db()", True, f"found {len(wx_db_list)} MSG database file(s)")
            for index, item in enumerate(wx_db_list[:5], start=1):
                print(f"  DB {index}: {item.get('db_path', '')}")
        else:
            print_check("pywxdump.get_wx_db()", False, "No MSG database files found under the default WeChat path")
    except Exception as exc:  # pragma: no cover - diagnostic path
        print_check("pywxdump WeChat scan", False, repr(exc))
        print("Traceback:")
        traceback.print_exc()
        return 1

    print()
    print("Recommended next step:")
    print("1. If get_wx_info() passed, open MemorySave and click '自动导入'.")
    print("2. If get_wx_info() failed but get_wx_db() found files, open WeChat first and try again.")
    print("3. If Weixin.exe compatibility shows FAIL, your current Weixin version is not supported for auto import.")
    print("4. In that case, use '从路径导入' with a decrypted database file or directory.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
