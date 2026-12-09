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
        /* 与前端设计系统（theme.css）保持同一套色板，避免手册页像另一个系统 */
        .dms-manual {{ max-width: 860px; margin: 0 auto; padding: 8px 4px 24px;
          font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif;
          line-height: 1.75; color: #344054; font-size: 14px; }}
        .dms-manual h1 {{ font-size: 24px; font-weight: 700; letter-spacing: -0.4px;
          color: #101828; margin: 0 0 20px; padding-bottom: 16px;
          border-bottom: 1px solid #EAECF0; }}
        .dms-manual h2 {{ font-size: 18px; font-weight: 600; color: #101828;
          margin: 32px 0 12px; padding-left: 12px; border-left: 3px solid #2D5BE3; line-height: 1.4; }}
        .dms-manual h3 {{ font-size: 15px; font-weight: 600; color: #1D2939; margin: 22px 0 8px; }}
        .dms-manual p {{ margin: 10px 0; }}
        .dms-manual a {{ color: #2D5BE3; text-decoration: none; }}
        .dms-manual a:hover {{ text-decoration: underline; }}
        .dms-manual ul, .dms-manual ol {{ padding-left: 22px; margin: 10px 0; }}
        .dms-manual li {{ margin: 4px 0; }}
        .dms-manual table {{ border-collapse: collapse; width: 100%; margin: 14px 0; font-size: 13px; }}
        .dms-manual th, .dms-manual td {{ border: 1px solid #EAECF0; padding: 9px 12px; text-align: left; }}
        .dms-manual th {{ background: #FAFBFC; color: #475467; font-weight: 600; }}
        .dms-manual code {{ background: #F2F4F7; color: #344054; padding: 2px 6px;
          border-radius: 5px; font-size: 12.5px; }}
        .dms-manual pre {{ background: #0E1526; color: #E4E7EC; padding: 16px 18px;
          border-radius: 10px; overflow-x: auto; }}
        .dms-manual pre code {{ background: transparent; color: inherit; padding: 0; }}
        .dms-manual blockquote {{ border-left: 3px solid #DC6803; background: #FBF0E4;
          color: #7A3E00; margin: 14px 0; padding: 10px 16px; border-radius: 0 8px 8px 0; }}
        .dms-manual blockquote p {{ margin: 4px 0; }}
        .dms-manual hr {{ border: none; border-top: 1px solid #EAECF0; margin: 24px 0; }}
        .dms-manual img {{ max-width: 100%; height: auto; border-radius: 8px; }}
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
