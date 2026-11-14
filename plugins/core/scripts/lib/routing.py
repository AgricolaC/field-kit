"""Referenced Markdown corpus loading for flow routing discovery."""
import re
from pathlib import Path
from urllib.parse import unquote, urlsplit


_MARKDOWN_LINK = re.compile(
    r"\]\(\s*(?:<([^>]+)>|([^\s)]+))(?:\s+[^)]*)?\)"
)
_MARKDOWN_SUFFIXES = {".md", ".markdown"}


def load_routing_corpus(entry: Path, root: Path) -> str:
    """Read entry markdown and every reachable local markdown reference once.

    Links are resolved relative to the document containing them. Anchors and
    query strings do not affect the target path. External, missing,
    non-Markdown, and root-escaping targets are ignored.
    """
    root = Path(root).resolve()
    entry = Path(entry).resolve()

    def contained(path: Path) -> bool:
        try:
            path.relative_to(root)
        except ValueError:
            return False
        return True

    if not contained(entry) or not entry.is_file():
        return ""

    pending = [entry]
    visited: set[Path] = set()
    documents: list[str] = []
    while pending:
        source = pending.pop(0).resolve()
        if source in visited or not contained(source) or not source.is_file():
            continue
        visited.add(source)
        text = source.read_text(errors="replace")
        documents.append(text)

        for match in _MARKDOWN_LINK.finditer(text):
            raw_target = match.group(1) or match.group(2) or ""
            try:
                parsed = urlsplit(raw_target)
            except ValueError:
                continue
            if parsed.scheme or parsed.netloc or not parsed.path:
                continue
            target_name = unquote(parsed.path)
            if Path(target_name).suffix.lower() not in _MARKDOWN_SUFFIXES:
                continue
            target = (source.parent / target_name).resolve()
            if not contained(target) or not target.is_file():
                continue
            if target not in visited:
                pending.append(target)

    return "\n".join(documents)
