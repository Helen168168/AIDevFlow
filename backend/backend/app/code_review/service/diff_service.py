import re

from collections.abc import Callable
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import PurePosixPath
from typing import Literal

import tiktoken

ReviewSide = Literal['frontend', 'backend', 'mixed']
DiffFile = tuple[str, str, ReviewSide]
TokenCounter = Callable[[str], int]


@dataclass(frozen=True)
class DiffCoverageFile:
    path: str
    reason: str
    line_ranges: tuple[dict[str, str], ...] = ()


@dataclass(frozen=True)
class DiffBatch:
    side: ReviewSide
    content: str
    paths: tuple[str, ...]
    line_ranges: tuple[dict[str, str], ...]
    input_tokens: int


@dataclass
class PreparedDiff:
    batches: list[DiffBatch] = field(default_factory=list)
    skipped_files: list[DiffCoverageFile] = field(default_factory=list)
    unreviewed_files: list[DiffCoverageFile] = field(default_factory=list)


class DiffPreparationService:
    """Filter and batch unified diff without truncating reviewable code."""

    _DIFF_HEADER = re.compile(r'(?m)^diff --git a/(.+?) b/(.+?)$')
    _HUNK_HEADER = re.compile(r'^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@(.*)$')
    _FRONTEND_SUFFIXES = {'.vue', '.ts', '.js'}

    @classmethod
    def count_tokens(cls, value: str, *, model: str) -> int:
        return cls._token_counter(model)(value)

    @classmethod
    def prepare(cls, diff: str, *, max_tokens: int, model: str) -> PreparedDiff:  # ruff: ignore[complex-structure]
        if max_tokens <= 0:
            raise ValueError('max_tokens must be positive')
        count_tokens = cls._token_counter(model)
        prepared = PreparedDiff()
        files: list[DiffFile] = []
        for path, section in cls._split_files(diff):
            if cls._is_binary(section):
                prepared.skipped_files.append(DiffCoverageFile(path, '二进制文件不进入审查批次'))
                continue
            side = cls._review_side(path)
            if side is None:
                prepared.skipped_files.append(DiffCoverageFile(path, cls._skip_reason(path)))
            else:
                files.append((path, section, side))
        if not files:
            return prepared

        if count_tokens(''.join(item[1] for item in files)) <= max_tokens:
            prepared.batches.append(cls._make_batch(files, count_tokens))
            return prepared

        for module_files in cls._group_by_module(files):
            if count_tokens(''.join(item[1] for item in module_files)) <= max_tokens:
                prepared.batches.append(cls._make_batch(module_files, count_tokens))
                continue
            units: list[tuple[str, str, ReviewSide]] = []
            for path, section, side in module_files:
                if count_tokens(section) <= max_tokens:
                    units.append((path, section, side))
                    continue
                split_units, unreviewed = cls._split_large_file(
                    path, section, max_tokens=max_tokens, count_tokens=count_tokens
                )
                units.extend((path, unit, side) for unit in split_units)
                prepared.unreviewed_files.extend(unreviewed)
            prepared.batches.extend(cls._pack_units(units, max_tokens=max_tokens, count_tokens=count_tokens))
        return prepared

    @classmethod
    def _make_batch(cls, files: list[DiffFile], count_tokens: TokenCounter) -> DiffBatch:
        content = ''.join(item[1] for item in files)
        sides = {item[2] for item in files}
        side: ReviewSide = next(iter(sides)) if len(sides) == 1 else 'mixed'
        return DiffBatch(
            side,
            content,
            tuple(dict.fromkeys(item[0] for item in files)),
            cls._line_ranges(content),
            count_tokens(content),
        )

    @classmethod
    def _group_by_module(cls, files: list[DiffFile]) -> list[list[DiffFile]]:
        groups: dict[str, list[DiffFile]] = {}
        for path, section, side in files:
            parts = PurePosixPath(path).parts
            if side == 'backend' and len(parts) > 3:
                key = f'backend:{parts[3]}'
            elif side == 'frontend' and len(parts) > 2:
                key = f'frontend:{parts[2]}'
            else:
                key = f'file:{path}'
            groups.setdefault(key, []).append((path, section, side))
        return list(groups.values())

    @classmethod
    def _split_files(cls, diff: str) -> list[tuple[str, str]]:
        matches = list(cls._DIFF_HEADER.finditer(diff))
        if not matches:
            return [('unknown', diff)]
        return [
            (m.group(2), diff[m.start() : matches[i + 1].start() if i + 1 < len(matches) else len(diff)])
            for i, m in enumerate(matches)
        ]

    @staticmethod
    def _is_binary(section: str) -> bool:
        return 'GIT binary patch' in section or 'Binary files ' in section

    @classmethod
    def _review_side(cls, path: str) -> Literal['frontend', 'backend'] | None:
        normalized = PurePosixPath(path.lower())
        parts = normalized.parts
        if len(parts) >= 3 and parts[:2] == ('frontend', 'src') and normalized.suffix in cls._FRONTEND_SUFFIXES:
            return 'frontend'
        if len(parts) >= 4 and parts[:3] == ('backend', 'backend', 'app') and normalized.suffix == '.py':
            return 'backend'
        return None

    @staticmethod
    def _skip_reason(path: str) -> str:
        suffix = PurePosixPath(path.lower()).suffix
        if path.lower().startswith('frontend/src/') and suffix not in DiffPreparationService._FRONTEND_SUFFIXES:
            return '前端首版仅审查 frontend/src/ 下的 .vue、.ts、.js 文件'
        if path.lower().startswith('backend/backend/app/') and suffix != '.py':
            return '后端首版仅审查 backend/backend/app/ 下的 .py 文件'
        if path == 'unknown':
            return '无法解析 unified diff 文件头'
        return '文件不在首版审查范围'

    @classmethod
    def _split_large_file(
        cls, path: str, section: str, *, max_tokens: int, count_tokens: TokenCounter
    ) -> tuple[list[str], list[DiffCoverageFile]]:
        lines = section.splitlines(keepends=True)
        starts = [i for i, line in enumerate(lines) if line.startswith('@@ ')]
        if not starts:
            return [], [DiffCoverageFile(path, '文件差异超过单批预算且没有可拆分的改动块')]
        header = ''.join(lines[: starts[0]])
        if count_tokens(header) >= max_tokens:
            return [], [DiffCoverageFile(path, '文件元信息超过单批输入预算')]
        units, unreviewed = [], []
        for i, start in enumerate(starts):
            end = starts[i + 1] if i + 1 < len(starts) else len(lines)
            hunk_lines = lines[start:end]
            if count_tokens(header + ''.join(hunk_lines)) <= max_tokens:
                units.append(header + ''.join(hunk_lines))
            else:
                chunks, reasons = cls._split_hunk(
                    path, hunk_lines, file_header=header, max_tokens=max_tokens, count_tokens=count_tokens
                )
                units.extend(chunks)
                unreviewed.extend(reasons)
        return units, unreviewed

    @classmethod
    def _split_hunk(
        cls,
        path: str,
        lines: list[str],
        *,
        file_header: str,
        max_tokens: int,
        count_tokens: TokenCounter,
    ) -> tuple[list[str], list[DiffCoverageFile]]:
        match = cls._HUNK_HEADER.match(lines[0].rstrip('\r\n'))
        if match is None:
            return [], [DiffCoverageFile(path, '无法解析超限改动块的 unified diff 行号')]
        old_line, new_line, suffix = int(match.group(1)), int(match.group(3)), match.group(5)
        chunks, unreviewed, current = [], [], []
        old_start, new_start = old_line, new_line

        def render(body: list[str], old: int, new: int) -> str:
            old_count = sum(1 for line in body if not line.startswith(('+', '\\')))
            new_count = sum(1 for line in body if not line.startswith(('-', '\\')))
            return f'{file_header}@@ -{old},{old_count} +{new},{new_count} @@{suffix}\n{"".join(body)}'

        for line in lines[1:]:
            semantic_line = line[1:] if line[:1] in {'+', '-', ' '} else line
            is_boundary = not semantic_line.strip() or re.match(
                r'^\s*(?:async\s+def|def|class|function|export\s+(?:default\s+)?(?:class|function)|const\s+\w+\s*=)',
                semantic_line,
            )
            if current and is_boundary and count_tokens(render(current, old_start, new_start)) >= max_tokens * 3 // 5:
                chunks.append(render(current, old_start, new_start))
                current, old_start, new_start = [], old_line, new_line
            if count_tokens(render([*current, line], old_start, new_start)) <= max_tokens:
                current.append(line)
                old_line, new_line = cls._advance_line_numbers(line, old_line, new_line)
                continue
            if current:
                chunks.append(render(current, old_start, new_start))
                current, old_start, new_start = [], old_line, new_line
            if count_tokens(render([line], old_start, new_start)) > max_tokens:
                ranges = cls._range_for_body(path, old_start, new_start, [line])
                unreviewed.append(DiffCoverageFile(path, '单个代码行连同必要元信息超过单批输入预算', ranges))
                old_line, new_line = cls._advance_line_numbers(line, old_line, new_line)
                old_start, new_start = old_line, new_line
            else:
                current.append(line)
                old_line, new_line = cls._advance_line_numbers(line, old_line, new_line)
        if current:
            chunks.append(render(current, old_start, new_start))
        return chunks, unreviewed

    @staticmethod
    def _advance_line_numbers(line: str, old_line: int, new_line: int) -> tuple[int, int]:
        if line.startswith('+'):
            return old_line, new_line + 1
        if line.startswith('-'):
            return old_line + 1, new_line
        if line.startswith('\\'):
            return old_line, new_line
        return old_line + 1, new_line + 1

    @classmethod
    def _pack_units(cls, units: list[DiffFile], *, max_tokens: int, count_tokens: TokenCounter) -> list[DiffBatch]:
        batches, current, tokens = [], [], 0
        for unit in units:
            unit_tokens = count_tokens(unit[1])
            if current and tokens + unit_tokens > max_tokens:
                batches.append(cls._make_batch(current, count_tokens))
                current, tokens = [], 0
            current.append(unit)
            tokens += unit_tokens
        if current:
            batches.append(cls._make_batch(current, count_tokens))
        return batches

    @classmethod
    def _line_ranges(cls, content: str) -> tuple[dict[str, str], ...]:
        ranges = []
        for path, section in cls._split_files(content):
            for line in section.splitlines():
                match = cls._HUNK_HEADER.match(line)
                if match:
                    old_start, old_count = int(match.group(1)), int(match.group(2) or 1)
                    new_start, new_count = int(match.group(3)), int(match.group(4) or 1)
                    ranges.append({
                        'path': path,
                        'old_lines': cls._format_range(old_start, old_count),
                        'new_lines': cls._format_range(new_start, new_count),
                    })
        return tuple(ranges)

    @classmethod
    def _range_for_body(cls, path: str, old_start: int, new_start: int, body: list[str]) -> tuple[dict[str, str], ...]:
        old_count = sum(1 for line in body if not line.startswith(('+', '\\')))
        new_count = sum(1 for line in body if not line.startswith(('-', '\\')))
        return (
            {
                'path': path,
                'old_lines': cls._format_range(old_start, old_count),
                'new_lines': cls._format_range(new_start, new_count),
            },
        )

    @staticmethod
    def _format_range(start: int, count: int) -> str:
        if count == 0:
            return ''
        end = start + count - 1
        return str(start) if start == end else f'{start}-{end}'

    @staticmethod
    @lru_cache(maxsize=16)
    def _token_counter(model: str) -> Callable[[str], int]:
        try:
            encoding = tiktoken.encoding_for_model(model)
        except Exception:
            return lambda value: len(value.encode('utf-8'))
        return lambda value: len(encoding.encode(value))


diff_preparation_service = DiffPreparationService()
