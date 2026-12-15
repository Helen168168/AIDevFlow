import re

from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import PurePosixPath
from typing import Callable, Literal

import tiktoken

ReviewSide = Literal['frontend', 'backend']


@dataclass(frozen=True)
class DiffCoverageFile:
    path: str
    reason: str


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
    """按审查端筛选 unified diff，并创建保留行号的模型批次。"""

    _DIFF_HEADER = re.compile(r'(?m)^diff --git a/(.+?) b/(.+?)$')
    _HUNK_HEADER = re.compile(r'^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@(.*)$')
    _FRONTEND_SUFFIXES = {'.vue', '.ts', '.js'}

    @classmethod
    def count_tokens(cls, value: str, *, model: str) -> int:
        return cls._token_counter(model)(value)

    @classmethod
    def prepare(cls, diff: str, *, max_tokens: int, model: str) -> PreparedDiff:
        if max_tokens <= 0:
            raise ValueError('max_tokens must be positive')
        count_tokens = cls._token_counter(model)
        grouped: dict[ReviewSide, list[tuple[str, str]]] = {'frontend': [], 'backend': []}
        prepared = PreparedDiff()
        for path, section in cls._split_files(diff):
            side = cls._review_side(path)
            if side is None:
                prepared.skipped_files.append(DiffCoverageFile(path, cls._skip_reason(path, section)))
            else:
                grouped[side].append((path, section))

        for side in ('frontend', 'backend'):
            units: list[tuple[str, str]] = []
            for path, section in grouped[side]:
                if count_tokens(section) <= max_tokens:
                    units.append((path, section))
                    continue
                split_units, unreviewed = cls._split_large_file(
                    path, section, max_tokens=max_tokens, count_tokens=count_tokens
                )
                units.extend((path, unit) for unit in split_units)
                prepared.unreviewed_files.extend(unreviewed)
            prepared.batches.extend(cls._pack_units(side, units, max_tokens=max_tokens, count_tokens=count_tokens))
        return prepared

    @classmethod
    def _split_files(cls, diff: str) -> list[tuple[str, str]]:
        matches = list(cls._DIFF_HEADER.finditer(diff))
        if not matches:
            return [('unknown', diff)]
        return [
            (match.group(2), diff[match.start() : matches[index + 1].start() if index + 1 < len(matches) else len(diff)])
            for index, match in enumerate(matches)
        ]

    @classmethod
    def _review_side(cls, path: str) -> ReviewSide | None:
        normalized = PurePosixPath(path.lower())
        parts = normalized.parts
        if len(parts) >= 3 and parts[:2] == ('frontend', 'src') and normalized.suffix in cls._FRONTEND_SUFFIXES:
            return 'frontend'
        if len(parts) >= 4 and parts[:3] == ('backend', 'backend', 'app') and normalized.suffix == '.py':
            return 'backend'
        return None

    @staticmethod
    def _skip_reason(path: str, section: str) -> str:
        if 'GIT binary patch' in section or 'Binary files ' in section:
            return '二进制文件不进入审查批次'
        suffix = PurePosixPath(path.lower()).suffix
        if path.lower().startswith('frontend/src/') and suffix not in DiffPreparationService._FRONTEND_SUFFIXES:
            return '前端首版仅审查 frontend/src/ 下的 .vue、.ts、.js 文件'
        if path.lower().startswith('backend/backend/app/') and suffix != '.py':
            return '后端首版仅审查 backend/backend/app/ 下的 .py 文件'
        return '文件不在首版审查范围'

    @classmethod
    def _split_large_file(
        cls,
        path: str,
        section: str,
        *,
        max_tokens: int,
        count_tokens: Callable[[str], int],
    ) -> tuple[list[str], list[DiffCoverageFile]]:
        lines = section.splitlines(keepends=True)
        hunk_starts = [index for index, line in enumerate(lines) if line.startswith('@@ ')]
        if not hunk_starts:
            return [], [DiffCoverageFile(path, '文件差异超过单批预算且没有可拆分的改动块')]
        file_header = ''.join(lines[: hunk_starts[0]])
        if count_tokens(file_header) >= max_tokens:
            return [], [DiffCoverageFile(path, '文件元信息超过单批输入预算')]

        units: list[str] = []
        unreviewed: list[DiffCoverageFile] = []
        for index, start in enumerate(hunk_starts):
            end = hunk_starts[index + 1] if index + 1 < len(hunk_starts) else len(lines)
            hunk = ''.join(lines[start:end])
            if count_tokens(file_header + hunk) <= max_tokens:
                units.append(file_header + hunk)
                continue
            split_hunks, reasons = cls._split_hunk(
                path,
                lines[start:end],
                file_header=file_header,
                max_tokens=max_tokens,
                count_tokens=count_tokens,
            )
            units.extend(split_hunks)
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
        count_tokens: Callable[[str], int],
    ) -> tuple[list[str], list[DiffCoverageFile]]:
        match = cls._HUNK_HEADER.match(lines[0].rstrip('\r\n'))
        if match is None:
            return [], [DiffCoverageFile(path, '无法解析超限改动块的 unified diff 行号')]
        old_line, new_line = int(match.group(1)), int(match.group(3))
        suffix = match.group(5)
        chunks: list[str] = []
        unreviewed: list[DiffCoverageFile] = []
        current: list[str] = []
        chunk_old_start, chunk_new_start = old_line, new_line

        def render(body: list[str], old_start: int, new_start: int) -> str:
            old_count = sum(1 for line in body if not line.startswith(('+', '\\')))
            new_count = sum(1 for line in body if not line.startswith(('-', '\\')))
            return f'{file_header}@@ -{old_start},{old_count} +{new_start},{new_count} @@{suffix}\n{"".join(body)}'

        for line in lines[1:]:
            candidate = render([*current, line], chunk_old_start, chunk_new_start)
            if count_tokens(candidate) <= max_tokens:
                current.append(line)
                old_line, new_line = cls._advance_line_numbers(line, old_line, new_line)
                continue
            if current:
                chunks.append(render(current, chunk_old_start, chunk_new_start))
                current = []
                chunk_old_start, chunk_new_start = old_line, new_line
            single = render([line], chunk_old_start, chunk_new_start)
            if count_tokens(single) > max_tokens:
                unreviewed.append(DiffCoverageFile(path, f'第 {new_line} 行连同必要元信息超过单批输入预算'))
                old_line, new_line = cls._advance_line_numbers(line, old_line, new_line)
                chunk_old_start, chunk_new_start = old_line, new_line
            else:
                current.append(line)
                old_line, new_line = cls._advance_line_numbers(line, old_line, new_line)
        if current:
            chunks.append(render(current, chunk_old_start, chunk_new_start))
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

    @staticmethod
    def _pack_units(
        side: ReviewSide,
        units: list[tuple[str, str]],
        *,
        max_tokens: int,
        count_tokens: Callable[[str], int],
    ) -> list[DiffBatch]:
        batches: list[DiffBatch] = []
        contents: list[str] = []
        paths: list[str] = []
        tokens = 0
        for path, content in units:
            content_tokens = count_tokens(content)
            if contents and tokens + content_tokens > max_tokens:
                batch_content = ''.join(contents)
                batches.append(
                    DiffBatch(
                        side,
                        batch_content,
                        tuple(dict.fromkeys(paths)),
                        DiffPreparationService._line_ranges(batch_content),
                        tokens,
                    )
                )
                contents, paths, tokens = [], [], 0
            contents.append(content)
            paths.append(path)
            tokens += content_tokens
        if contents:
            batch_content = ''.join(contents)
            batches.append(
                DiffBatch(
                    side,
                    batch_content,
                    tuple(dict.fromkeys(paths)),
                    DiffPreparationService._line_ranges(batch_content),
                    tokens,
                )
            )
        return batches

    @classmethod
    def _line_ranges(cls, content: str) -> tuple[dict[str, str], ...]:
        ranges: list[dict[str, str]] = []
        for path, section in cls._split_files(content):
            old_starts: list[int] = []
            old_ends: list[int] = []
            new_starts: list[int] = []
            new_ends: list[int] = []
            for line in section.splitlines():
                match = cls._HUNK_HEADER.match(line)
                if match is None:
                    continue
                old_start, old_count = int(match.group(1)), int(match.group(2) or 1)
                new_start, new_count = int(match.group(3)), int(match.group(4) or 1)
                old_starts.append(old_start)
                old_ends.append(old_start + max(old_count, 1) - 1)
                new_starts.append(new_start)
                new_ends.append(new_start + max(new_count, 1) - 1)
            ranges.append({
                'path': path,
                'old_lines': cls._format_range(old_starts, old_ends),
                'new_lines': cls._format_range(new_starts, new_ends),
            })
        return tuple(ranges)

    @staticmethod
    def _format_range(starts: list[int], ends: list[int]) -> str:
        if not starts:
            return '—'
        start, end = min(starts), max(ends)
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
