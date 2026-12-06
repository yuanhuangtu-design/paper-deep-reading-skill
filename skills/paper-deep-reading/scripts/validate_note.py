#!/usr/bin/env python3
"""Read-only checks for four-dimensional notes, not a scientific evidence audit."""

from __future__ import annotations

import argparse
import json
import os
import re
from pathlib import Path, PureWindowsPath
from urllib.parse import unquote


COVERAGE = {"full-text", "partial-text", "abstract-only"}
SUPPLEMENTS = {"checked", "partial", "unavailable", "not-applicable"}
ARTICLE_TYPES = {"empirical", "methods", "review", "consensus", "theory", "mixed"}
IMAGE = re.compile(
    r"!\[[^\]\n]*\]\(\s*(?:<(?P<angle>[^>\n]+)>|(?P<bare>(?:\\.|[^\s)])+))"
    r"(?:\s+\"[^\"\n]*\"|\s+'[^'\n]*')?\s*\)"
    r"|!\[\[(?P<wiki>[^\]\n]+)\]\]"
)


def prose_only(text: str) -> str:
    """Keep line positions but exclude fenced code and HTML comments."""
    text = re.sub(r"<!--.*?-->", lambda m: "\n" * m.group().count("\n"), text, flags=re.S)
    result, marker, length = [], "", 0
    for line in text.splitlines():
        fence = re.match(r"^\s{0,3}(`{3,}|~{3,})(.*)$", line)
        if fence:
            run, tail = fence.groups()
            if not marker:
                marker, length = run[0], len(run)
            elif run[0] == marker and len(run) >= length and not tail.strip():
                marker, length = "", 0
            result.append("")
        else:
            result.append("" if marker else line)
    return "\n".join(result)


def metadata(text: str) -> tuple[dict[str, str], str, list[str]]:
    """Read the documented flat scalar fields; this is not a full YAML parser."""
    match = re.match(r"\A---\r?\n(.*?)\r?\n---(?:\r?\n|$)", text, re.S)
    if not match:
        return {}, text, ["缺少或未闭合的 frontmatter"]
    fields, errors = {}, []
    for line in match[1].splitlines():
        item = re.match(r"^([A-Za-z_][A-Za-z_0-9]*):[ \t]*(.*)$", line)
        if not item:
            continue
        key, raw = item.groups()
        if key in fields:
            errors.append(f"重复元数据：{key}")
        if raw.startswith('"'):
            try:
                value, end = json.JSONDecoder().raw_decode(raw)
                remaining = raw[end:]
                if not isinstance(value, str) or (remaining.strip() and not remaining.lstrip().startswith("#")):
                    raise ValueError("not a quoted scalar")
            except ValueError:
                errors.append(f"元数据 {key} 请使用模板中的单行字符串格式")
                value = ""
        elif raw.startswith("'"):
            quoted = re.fullmatch(r"'((?:[^']|'')*)'\s*(?:#.*)?", raw)
            value = quoted[1].replace("''", "'") if quoted else ""
            if quoted is None:
                errors.append(f"元数据 {key} 的引号未闭合")
        else:
            value = re.split(r"\s+#", raw, maxsplit=1)[0].strip()
            if value in {"null", "~"}:
                value = ""
        fields[key] = value
    return fields, text[match.end():], errors


def expected_storage(title: str) -> str:
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "", title).strip().rstrip(". ")
    device = name.split(".", 1)[0].upper()
    if device in {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)), *(f"LPT{i}" for i in range(1, 10))}:
        name += "-paper"
    return name


def filesystem_path(path: Path) -> Path:
    """Use Windows extended paths for I/O, preserving normal paths in reports."""
    value = str(path.absolute())
    if os.name == "nt" and not value.startswith("\\\\?\\"):
        if value.startswith("\\\\"):
            value = "\\\\?\\UNC\\" + value[2:]
        else:
            value = "\\\\?\\" + value
    return Path(value)


def validate_note(note: Path, check_layout: bool = False) -> dict:
    note = note.expanduser().resolve()
    errors, warnings = [], []
    report = {"note": str(note), "valid": False, "errors": errors, "warnings": warnings,
              "scope": "结构与图片路径检查；不核实科学证据"}
    try:
        text = filesystem_path(note).read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError) as exc:
        errors.append(f"无法读取 UTF-8 笔记：{exc}")
        return report

    fields, body, issues = metadata(text)
    errors.extend(issues)
    for key in ("title", "note_type", "article_type", "source_coverage", "supplement_coverage"):
        if not fields.get(key):
            errors.append(f"缺少元数据：{key}")
    for key, values in (("note_type", {"paper-deep-reading"}), ("article_type", ARTICLE_TYPES),
                        ("source_coverage", COVERAGE), ("supplement_coverage", SUPPLEMENTS)):
        if fields.get(key) and fields[key] not in values:
            errors.append(f"不支持的 {key}：{fields[key]}")

    prose = prose_only(body)
    if not re.search(r"^#\s+\S", prose, re.M):
        errors.append("缺少论文一级标题")
    headings = [(m[1].strip(), m.start(), m.end()) for m in re.finditer(r"^##[ \t]+(.+)$", prose, re.M)]
    positions = []
    for label, pattern in (("核心结论", r"^核心结论(?:$|[｜|：: ])"), ("What", r"^What(?:$|[｜|：: ])"),
                           ("Why", r"^Why(?:$|[｜|：: ])"), ("How", r"^How(?:$|[｜|：: ])"),
                           ("So what", r"^So\s+what(?:$|[｜|：: ])")):
        found = [(start, end) for title, start, end in headings if re.search(pattern, title, re.I)]
        if len(found) != 1:
            errors.append(f"需要且只能有一个 {label} 二级标题")
        else:
            positions.append((label, *found[0]))
    if len(positions) == 5:
        if [p[1] for p in positions] != sorted(p[1] for p in positions):
            errors.append("顺序应为核心结论、What、Why、How、So what")
        how = prose[positions[3][2]:positions[4][1]]
        # Results grouping and conclusion-led legacy notes are both supported.
        # Their factual findings and table completeness need source review.
        has_conclusion = re.search(r"^#{3,6}[ \t]+结论\s*\d+[：:]\s*\S", how, re.M)
        has_result = re.search(r"^#{3,6}[ \t]+(?:Result|结果)\s*\d+(?:[｜|：:]|[ \t]+)\s*\S", how, re.M | re.I)
        if not (has_conclusion or has_result):
            errors.append("How 缺少 Results 分组或结论条目")
    for label in ("证据索引", "阅读覆盖"):
        if not any(title.startswith(label) for title, _, _ in headings):
            errors.append(f"缺少 {label} 二级标题")

    if check_layout and fields.get("title"):
        storage = fields.get("storage_name") or expected_storage(fields["title"])
        if storage in {"", ".", ".."} or re.search(r'[/\\<>:"|?*\x00-\x1f]', storage) or storage.endswith((".", " ")):
            errors.append("storage_name 不是有效的单层目录名")
        elif note.parent.name != storage or note.name != f"精读—{storage}.md":
            errors.append(f"目录/文件名应为 {storage}/精读—{storage}.md")

    for image_match in IMAGE.finditer(prose):
        target = image_match["angle"] or image_match["bare"] or image_match["wiki"].split("|", 1)[0]
        target = re.sub(r"\\([ ()])", r"\1", target)
        if re.match(r"^(?:https?|data):", target, re.I):
            warnings.append(f"远程/内嵌图片未核验可用性：{target[:100]}")
            continue
        relative = unquote(target.split("#", 1)[0])
        if not relative or Path(relative).is_absolute() or PureWindowsPath(relative).drive or relative.startswith(("/", "\\")):
            errors.append(f"图片必须使用论文目录内的相对路径：{target}")
            continue
        try:
            asset = (note.parent / relative.replace("\\", "/")).resolve()
            if not asset.is_relative_to(note.parent):
                errors.append(f"图片指向论文目录之外：{target}")
            elif not filesystem_path(asset).is_file():
                errors.append(f"图片不存在：{target}")
        except (OSError, ValueError) as exc:
            errors.append(f"图片路径无效：{target}（{exc}）")
    unmatched = IMAGE.sub("", prose)
    if re.search(r"!\[", unmatched):
        errors.append("存在无法核验的图片语法；请改用内联相对路径或 Obsidian 嵌入")
    if fields.get("source_coverage") == "abstract-only":
        warnings.append("仅有摘要：本报告不能确认全文方法、图表或结论边界")
    report["valid"] = not errors
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("note", type=Path)
    parser.add_argument("--check-layout", action="store_true", help="另检查论文目录和文件名")
    parser.add_argument("--mode", choices=("deep",), default="deep", help=argparse.SUPPRESS)
    args = parser.parse_args()
    report = validate_note(args.note, args.check_layout)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
