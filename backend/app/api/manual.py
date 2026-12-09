"""User-manual route — renders docs/使用手册.md as HTML in-process.

Mirrors the legacy Flask version's /user-manual: the Markdown file ships with
the project, is converted once and cached by mtime, so edits take effect on
the next request without a rebuild.
"""

import importlib
from pathlib import Path

from fastapi import APIRouter, Depends
from fastapi.responses import HTMLResponse

from backend.app.api.deps import get_current_user
from backend.app.models.user import User

router = APIRouter()

_PROJECT_ROOT = Path(__file__).resolve().parents[3]
_MANUAL_PATH = _PROJECT_ROOT / "docs" / "使用手册.md"
_cache = {"mtime": None, "html": None}


def _render_manual() -> str:
    try:
        mtime = _MANUAL_PATH.stat().st_mtime
    except OSError:
        return "<p>未找到用户手册文件。</p>"

    if _cache["mtime"] == mtime and _cache["html"] is not None:
        return _cache["html"]

    try:
        md = importlib.import_module("markdown")
        html = md.markdown(
            _MANUAL_PATH.read_text(encoding="utf-8"),
            extensions=["extra", "fenced_code", "tables", "toc"],
            output_format="html",
        )
    except Exception:
        return "<p>用户手册渲染失败，请检查依赖。</p>"

    styled = f"""
    <div class="dms-manual">
      <style>
        .dms-manual {{ max-width: 900px; margin: 0 auto; padding: 24px;
          font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Microsoft YaHei", sans-serif;
          line-height: 1.7; color: #303133; }}
        .dms-manual h1 {{ font-size: 26px; border-bottom: 2px solid #409eff; padding-bottom: 8px; }}
        .dms-manual h2 {{ font-size: 21px; margin-top: 28px; border-left: 4px solid #409eff; padding-left: 10px; }}
        .dms-manual h3 {{ font-size: 17px; margin-top: 20px; }}
        .dms-manual table {{ border-collapse: collapse; width: 100%; margin: 12px 0; }}
        .dms-manual th, .dms-manual td {{ border: 1px solid #dcdfe6; padding: 8px 12px; text-align: left; }}
        .dms-manual th {{ background: #f5f7fa; }}
        .dms-manual code {{ background: #f5f7fa; padding: 2px 6px; border-radius: 4px; }}
        .dms-manual pre {{ background: #282c34; color: #abb2bf; padding: 16px; border-radius: 6px; overflow-x: auto; }}
        .dms-manual blockquote {{ border-left: 4px solid #e6a23c; background: #fdf6ec;
          margin: 12px 0; padding: 10px 16px; }}
      </style>
      {html}
    </div>
    """
    _cache["mtime"] = mtime
    _cache["html"] = styled
    return styled


@router.get("/user-manual", response_class=HTMLResponse)
def user_manual(current_user: User = Depends(get_current_user)):
    """Return the rendered user manual (requires login)."""
    return _render_manual()
