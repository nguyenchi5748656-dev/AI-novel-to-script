"""启动 Web 前端 — AI 小说转剧本工具。

用法:
    python run_web.py
    # 浏览器打开 http://localhost:8000
"""

import sys
import webbrowser
from pathlib import Path

# 确保项目根目录在 sys.path 中
sys.path.insert(0, str(Path(__file__).parent))

if __name__ == "__main__":
    import uvicorn
    print("\n  AI 小说转剧本工具 — Web 前端")
    print("  浏览器打开 http://localhost:8000\n")
    webbrowser.open("http://localhost:8000")
    uvicorn.run("src.web.server:app", host="127.0.0.1", port=8000, reload=True)
