#!/usr/bin/env python3
"""Claude Desktop 纯净汉化补丁 — 仅写入 JSON 资源 + 语言白名单 + locale 配置。

完全不触碰 JS chunk，不会引入性能问题。

用法:
    python pure_patch.py                          # 自动检测 WindowsApps 下的 Claude
    python pure_patch.py --app-dir "C:\..."        # 手动指定 Claude 的 app 目录
    python pure_patch.py --restore                  # 恢复英文
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import stat
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RESOURCES = ROOT / "resources"
BACKUP_ROOT = Path(os.environ["LOCALAPPDATA"]) / "Claude-zh-CN-pure-backup"
CONFIG_PATH = Path(os.environ["APPDATA"]) / "Claude-3p" / "config.json"


def find_claude_package() -> Path | None:
    base = Path(r"C:\Program Files\WindowsApps")
    if not base.exists():
        return None
    candidates = sorted(base.glob("Claude_*_x64__*/app/resources/en-US.json"), reverse=True)
    return candidates[0].parent.parent if candidates else None


def iter_assets_dirs(app_resources: Path) -> list[Path]:
    assets_root = app_resources / "ion-dist" / "assets"
    if not assets_root.exists():
        return []
    dirs = {p.parent for p in assets_root.rglob("index-*.js") if p.is_file()}
    return sorted(dirs, key=lambda p: str(p).lower(), reverse=True)


def backup_file(path: Path, app_resources: Path) -> None:
    if not path.exists():
        return
    rel = path.relative_to(app_resources)
    dst = BACKUP_ROOT / rel
    dst.parent.mkdir(parents=True, exist_ok=True)
    if not dst.exists():
        try:
            shutil.copy2(str(path), str(dst))
        except OSError:
            pass


def copy2_best_effort(src: Path, dst: Path, *, context: str) -> bool:
    try:
        shutil.copy2(str(src), str(dst))
        return True
    except PermissionError:
        if dst.exists():
            try:
                dst.chmod(dst.stat().st_mode | stat.S_IWRITE)
            except OSError:
                pass
        try:
            shutil.copy2(str(src), str(dst))
            return True
        except OSError as e:
            print(f"  Error: {context}: {e}")
            return False
    except OSError as e:
        print(f"  Error: {context}: {e}")
        return False


def write_text_best_effort(path: Path, text: str, *, context: str) -> bool:
    try:
        path.write_text(text, encoding="utf-8")
        return True
    except OSError:
        return False


def patch_whitelist(app_resources: Path) -> str | None:
    assets_dirs = iter_assets_dirs(app_resources)
    if not assets_dirs:
        print("  No index-*.js found")
        return None
    candidates = [p for d in assets_dirs for p in sorted(d.glob("index-*.js"))]
    if not candidates:
        return None
    touched = []
    for path in candidates:
        text = path.read_text(encoding="utf-8")
        backup_file(path, app_resources)
        if '"zh-CN"' in text:
            touched.append(path.name)
            continue
        m = re.search(r'(\["en-US"(?:,"[a-zA-Z]{2,3}(?:-[a-zA-Z0-9]{2,4})*")+)\]', text)
        if m:
            original = m.group(0)
            patched = original[:-1] + ',"zh-CN"]'
            text = text.replace(original, patched, 1)
            if write_text_best_effort(path, text, context="whitelist"):
                touched.append(path.name)
    return ", ".join(touched) if touched else None


def set_locale(locale: str = "zh-CN") -> bool:
    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    data = {}
    if CONFIG_PATH.exists():
        try:
            data = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            pass
    if data.get("locale") == locale:
        return True
    data["locale"] = locale
    return write_text_best_effort(CONFIG_PATH,
        json.dumps(data, ensure_ascii=False, indent=2) + "\n",
        context="locale config")


def install(app_dir: Path) -> int:
    app_resources = app_dir / "resources"
    if not app_resources.exists():
        raise SystemExit(f"resources not found: {app_resources}")

    files = [
        (RESOURCES / "desktop-zh-CN.json", app_resources / "zh-CN.json"),
        (RESOURCES / "frontend-zh-CN.json", app_resources / "ion-dist" / "i18n" / "zh-CN.json"),
        (RESOURCES / "statsig-zh-CN.json", app_resources / "ion-dist" / "i18n" / "statsig" / "zh-CN.json"),
    ]

    BACKUP_ROOT.mkdir(parents=True, exist_ok=True)

    # 1. JSON resources
    print("[1/3] Copying zh-CN JSON resources...")
    for src, dst in files:
        if not src.exists():
            raise SystemExit(f"Missing: {src}")
        dst.parent.mkdir(parents=True, exist_ok=True)
        backup_file(dst, app_resources)
        if not copy2_best_effort(src, dst, context=f"copy {dst.name}"):
            return 1
    print("  OK")

    # 2. Whitelist
    print("[2/3] Patching language whitelist...")
    wl = patch_whitelist(app_resources)
    print(f"  {'OK' if wl else 'skipped'}")

    # 3. Locale
    print("[3/3] Setting locale=zh-CN...")
    ok = set_locale("zh-CN")
    print(f"  {'OK' if ok else 'skipped'}")

    print(f"\nDone. Backup: {BACKUP_ROOT}")
    print("Restart Claude Desktop to apply.")
    return 0


def restore(app_dir: Path) -> int:
    app_resources = app_dir / "resources"

    targets = [
        app_resources / "zh-CN.json",
        app_resources / "ion-dist" / "i18n" / "zh-CN.json",
        app_resources / "ion-dist" / "i18n" / "statsig" / "zh-CN.json",
    ]

    restored = 0
    for dst in targets:
        if not dst.exists():
            continue
        rel = dst.relative_to(app_resources)
        bak = BACKUP_ROOT / rel
        if bak.exists():
            try:
                shutil.copy2(str(bak), str(dst))
                restored += 1
            except OSError:
                pass
        dst.unlink(missing_ok=True)

    # Remove zh-CN from whitelist
    for assets_dir in iter_assets_dirs(app_resources):
        for path in sorted(assets_dir.glob("index-*.js")):
            bak = BACKUP_ROOT / path.relative_to(app_resources)
            if bak.exists():
                try:
                    shutil.copy2(str(bak), str(path))
                except OSError:
                    pass

    set_locale("en-US")
    print(f"Restored {restored} files. Locale set to en-US.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Claude Desktop Pure zh-CN Patch")
    parser.add_argument("--app-dir", type=str, default=None)
    parser.add_argument("--restore", action="store_true")
    args = parser.parse_args()

    app_dir = Path(args.app_dir) if args.app_dir else find_claude_package()
    if not app_dir or not app_dir.exists():
        raise SystemExit("Claude app directory not found. Use --app-dir.")

    return restore(app_dir) if args.restore else install(app_dir)


if __name__ == "__main__":
    raise SystemExit(main())
