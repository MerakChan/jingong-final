from __future__ import annotations

import sys
from pathlib import Path

from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from playwright.sync_api import sync_playwright


CURRENT_FILE = Path(__file__).resolve()
PROJECT_ROOT = CURRENT_FILE.parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.core.config import settings  # noqa: E402


DEFAULT_TARGET = Path(settings.xhs_storage_state_path)


def build_target_path(custom_path: str | None) -> Path:
    if custom_path:
        return Path(custom_path).expanduser().resolve()
    return DEFAULT_TARGET.resolve()


def wait_for_login(page) -> None:
    print("Browser is open. Complete Xiaohongshu login in the page.")
    print("After login, return to this terminal and press Enter to save state.")
    print("If the page is already logged in, just press Enter.")
    try:
        page.wait_for_load_state("domcontentloaded", timeout=15000)
    except PlaywrightTimeoutError:
        pass
    input()


def save_storage_state(target_path: Path) -> None:
    target_path.parent.mkdir(parents=True, exist_ok=True)
    login_url = "https://www.xiaohongshu.com"

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=False)
        context = browser.new_context(
            viewport={"width": 1440, "height": 960},
            locale="zh-CN",
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/124.0.0.0 Safari/537.36"
            ),
        )
        page = context.new_page()

        print(f"Opening: {login_url}")
        page.goto(login_url, wait_until="domcontentloaded", timeout=30000)
        wait_for_login(page)

        context.storage_state(path=str(target_path))
        browser.close()

    print(f"Saved Xiaohongshu storage state: {target_path}")
    print("Restart the backend and run Xiaohongshu crawl again.")


def main() -> None:
    custom_path = sys.argv[1] if len(sys.argv) > 1 else None
    target_path = build_target_path(custom_path)
    print(f"Target storage state file: {target_path}")
    save_storage_state(target_path)


if __name__ == "__main__":
    main()
