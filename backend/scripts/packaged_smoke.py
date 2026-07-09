import argparse
import subprocess
import sys
from pathlib import Path


DEFAULT_ROUTES = {
    "#dashboard": "求职进展总览",
    "#jobs": "岗位 JD 分析",
    "#resume-studio": "简历编辑、预览与导出",
    "#strategy": "AI 求职策略驾驶舱",
    "#evidence": "求职素材库",
    "#applications": "投递管道",
    "#settings": "运行配置",
}


def default_chrome_path() -> Path:
    candidates = [
        Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"),
        Path("/usr/bin/google-chrome"),
        Path("/usr/bin/chromium"),
        Path("/usr/bin/chromium-browser"),
    ]
    return next((path for path in candidates if path.exists()), candidates[0])


def dump_dom(chrome: Path, url: str) -> str:
    result = subprocess.run(
        [
            str(chrome),
            "--headless",
            "--disable-gpu",
            "--no-sandbox",
            "--virtual-time-budget=3000",
            "--dump-dom",
            url,
        ],
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    return result.stdout


def verify_route(chrome: Path, base_url: str, route: str, expected: str) -> None:
    url = f"{base_url.rstrip('/')}/{route}"
    dom = dump_dom(chrome, url)
    forbidden = ["Internal Server Error", "Traceback", "Uncaught", "<div id=\"root\"></div>"]
    missing = [text for text in forbidden if text in dom]
    if missing:
        raise AssertionError(f"{url} contains forbidden text: {', '.join(missing)}")
    if expected not in dom:
        raise AssertionError(f"{url} did not render expected text: {expected}")


def main() -> int:
    parser = argparse.ArgumentParser(description="验证打包后的 CareerPilot 前端页面可以由后端同源访问。")
    parser.add_argument("--base-url", default="http://127.0.0.1:8080", help="后端同源服务地址")
    parser.add_argument("--chrome", default=str(default_chrome_path()), help="Chrome/Chromium 可执行文件路径")
    args = parser.parse_args()

    chrome = Path(args.chrome)
    if not chrome.exists():
        print(f"Chrome 不存在，无法执行 packaged smoke: {chrome}", file=sys.stderr)
        return 2

    for route, expected in DEFAULT_ROUTES.items():
        verify_route(chrome, args.base_url, route, expected)
        print(f"ok {route} {expected}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
