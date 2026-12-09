import re

from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import PurePosixPath
from typing import Callable

import tiktoken


@dataclass(frozen=True)
class SkippedDiffFile:
    path: str
    reason: str


@dataclass
class PreparedDiff:
    batches: list[str] = field(default_factory=list)
    skipped_files: list[SkippedDiffFile] = field(default_factory=list)


class DiffPreparationService:
    """Filter non-reviewable files and create model-sized unified-diff batches."""

    _DIFF_HEADER = re.compile(r'(?m)^diff --git a/(.+?) b/(.+?)$')
    _BINARY_EXTENSIONS = {
        '.7z', '.avi', '.bmp', '.class', '.dll', '.doc', '.docx', '.exe', '.gif', '.gz', '.ico', '.jar',
        '.jpeg', '.jpg', '.mov', '.mp3', '.mp4', '.pdf', '.png', '.pyc', '.so', '.tar', '.tgz', '.ttf',
        '.webm', '.webp', '.woff', '.woff2', '.xls', '.xlsx', '.zip',
    }
    _GENERATED_NAMES = {
        'package-lock.json', 'pnpm-lock.yaml', 'yarn.lock', 'poetry.lock', 'composer.lock',
    }
    _GENERATED_SUFFIXES = ('.generated.py', '.generated.ts', '.generated.js', '.min.js', '.min.css', '.map')
    _ARTIFACT_DIRECTORIES = {
        'build', 'coverage', 'dist', 'node_modules', 'out', 'target', 'vendor', '.next', '.nuxt',
    }

    @classmethod
    def prepare(cls, diff: str, *, max_tokens: int, model: str) -> PreparedDiff:
        sections = cls._split_files(diff)
        reviewable: list[str] = []
        skipped: list[SkippedDiffFile] = []
        for path, section in sections:
            reason = cls._skip_reason(path, section)
            if reason:
                skipped.append(SkippedDiffFile(path=path, reason=reason))
            else:
                reviewable.append(section)
        return PreparedDiff(
            batches=cls._batch(reviewable, max_tokens=max_tokens, model=model),
            skipped_files=skipped,
        )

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
    def _skip_reason(cls, path: str, section: str) -> str | None:
        normalized = path.lower()
        file_path = PurePosixPath(normalized)
        if 'GIT binary patch' in section or 'Binary files ' in section:
            return 'binary file'
        if file_path.suffix in cls._BINARY_EXTENSIONS:
            return 'binary file extension'
        if any(part in cls._ARTIFACT_DIRECTORIES for part in file_path.parts[:-1]):
            return 'build artifact directory'
        if file_path.name in cls._GENERATED_NAMES or normalized.endswith(cls._GENERATED_SUFFIXES):
            return 'generated file'
        if '@generated' in section[:2000].lower() or 'code generated' in section[:2000].lower():
            return 'generated file marker'
        return None

    @classmethod
    def _batch(cls, sections: list[str], *, max_tokens: int, model: str) -> list[str]:
        if max_tokens <= 0:
            raise ValueError('max_tokens must be positive')
        count_tokens = cls._token_counter(model)

        batches: list[str] = []
        current: list[str] = []
        current_tokens = 0
        for section in sections:
            section_tokens = count_tokens(section)
            if section_tokens > max_tokens:
                if current:
                    batches.append(''.join(current))
                    current, current_tokens = [], 0
                batches.extend(cls._split_large_section(section, max_tokens=max_tokens, count_tokens=count_tokens))
                continue
            if current and current_tokens + section_tokens > max_tokens:
                batches.append(''.join(current))
                current, current_tokens = [], 0
            current.append(section)
            current_tokens += section_tokens
        if current:
            batches.append(''.join(current))
        return batches

    @staticmethod
    def _split_large_section(
        section: str,
        *,
        max_tokens: int,
        count_tokens: Callable[[str], int],
    ) -> list[str]:
        lines = section.splitlines(keepends=True)
        header_end = next((index for index, line in enumerate(lines) if line.startswith('@@ ')), min(4, len(lines)))
        header = ''.join(lines[:header_end])
        body = lines[header_end:]
        chunks: list[str] = []
        current = header
        for line in body:
            candidate = current + line
            if count_tokens(candidate) <= max_tokens:
                current = candidate
                continue
            if current != header:
                chunks.append(current)
                current = header
            if count_tokens(header + line) <= max_tokens:
                current = header + line
                continue
            for fragment in DiffPreparationService._split_text(line, header, max_tokens, count_tokens):
                chunks.append(header + fragment)
        if current != header:
            chunks.append(current)
        return chunks

    @staticmethod
    def _split_text(
        value: str,
        prefix: str,
        max_tokens: int,
        count_tokens: Callable[[str], int],
    ) -> list[str]:
        fragments: list[str] = []
        remaining = value
        while remaining:
            low, high = 1, len(remaining)
            best = 1
            while low <= high:
                middle = (low + high) // 2
                if count_tokens(prefix + remaining[:middle]) <= max_tokens:
                    best = middle
                    low = middle + 1
                else:
                    high = middle - 1
            fragments.append(remaining[:best])
            remaining = remaining[best:]
        return fragments

    @staticmethod
    @lru_cache(maxsize=16)
    def _token_counter(model: str) -> Callable[[str], int]:
        try:
            encoding = tiktoken.encoding_for_model(model)
        except Exception:
            # Some deployments do not ship tiktoken's vocabulary cache and cannot
            # download it. UTF-8 byte length is a conservative, offline upper bound.
            return lambda value: len(value.encode('utf-8'))
        return lambda value: len(encoding.encode(value))


diff_preparation_service = DiffPreparationService()
