"""Entry point for YTExporter local web dashboard."""

from __future__ import annotations

import logging
import sys
import threading
import time
import webbrowser
from pathlib import Path

import uvicorn

from ytexporter.config import AppPaths, ConfigStore
from ytexporter.server import create_app


def _setup_logging(log_file: Path) -> None:
    log_file.parent.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=[
            logging.FileHandler(log_file, encoding="utf-8"),
            logging.StreamHandler(sys.stdout),
        ],
    )


def _open_browser_later(url: str) -> None:
    time.sleep(0.9)
    try:
        webbrowser.open(url)
    except Exception:
        pass


def main() -> int:
    root = Path(__file__).resolve().parent
    paths = AppPaths.from_root(root)
    _setup_logging(paths.log_file)

    config_store = ConfigStore(paths.config_file)
    cfg = config_store.get()
    url = f"http://{cfg.host}:{cfg.port}"

    app = create_app(paths=paths, config_store=config_store)

    print(f"\n  YTExporter running at: {url}")
    print("  Close this window or press Ctrl+C to stop.\n")

    if "--no-browser" not in sys.argv:
        threading.Thread(target=_open_browser_later, args=(url,), daemon=True).start()

    try:
        uvicorn.run(app, host=cfg.host, port=cfg.port, log_level="warning")
    finally:
        app.state.manager.shutdown()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
