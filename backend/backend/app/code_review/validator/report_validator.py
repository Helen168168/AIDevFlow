import re

from dataclasses import dataclass

from backend.app.code_review.schema.execution import AgentResult, CodeReviewInput

_DIFF_PATH = re.compile(r'(?m)^diff --git a/(.+?) b/(.+?)\r?$')
_HUNK_HEADER = re.compile(r'^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@')
_LOCATION_SEPARATOR = re.compile(
    r'\s*(?:;|，|；|\n|\band\b|,(?=\s*`?(?:[ab]/)?[^\s,;()]+\.[A-Za-z0-9]+))\s*',
    re.IGNORECASE,
)
_LOCATION_ANNOTATION = re.compile(r'\s+(?:\([^\r\n()]+\)|\[[^\r\n\[\]]+\])\s*$')
_LOCATION_LINE = re.compile(r'(?::L?(\d+)(?:-L?(\d+))?|#L(\d+)(?:-L?(\d+))?)$')
_LOCATION_NAMED_LINE = re.compile(r'\blines?\s+(\d+)(?:\s*[-\u2013\u2014]\s*(\d+))?', re.IGNORECASE)
_LOCATION_SUMMARY_SUFFIX = re.compile(
    r'\s*\+\s*\d+\s+other\b[^\r\n]*$',
    re.IGNORECASE,
)
_RULE_PATH = re.compile(r'docs/[^\s,;，；)\]}><"\']+?\.md')


@dataclass(frozen=True)
class ParsedLocation:
    path: str
    start_line: int | None
    end_line: int | None


def _overlaps_any(start: int, end: int, ranges: list[tuple[int, int]]) -> bool:
    """Return whether a reported location contains at least one supplied line."""
    return any(start <= range_end and range_start <= end for range_start, range_end in ranges)


def _changed_line_ranges(diff: str) -> dict[str, list[tuple[int, int]]]:
    matches = list(_DIFF_PATH.finditer(diff))
    ranges: dict[str, list[tuple[int, int]]] = {}
    for index, match in enumerate(matches):
        old_path, new_path = match.groups()
        section_end = matches[index + 1].start() if index + 1 < len(matches) else len(diff)
        section = diff[match.end() : section_end]
        ranges.setdefault(old_path, [])
        ranges.setdefault(new_path, [])
        for line in section.splitlines():
            hunk = _HUNK_HEADER.match(line)
            if hunk is None:
                continue
            new_start = int(hunk.group(3))
            new_count = int(hunk.group(4) or 1)
            if new_count:
                ranges[new_path].append((new_start, new_start + new_count - 1))
    return ranges


def _parse_locations(code_location: str) -> list[ParsedLocation]:
    locations: list[ParsedLocation] = []
    for value in _LOCATION_SEPARATOR.split(code_location):
        normalized = value.strip().strip('`')
        # A model may append a summary such as
        # ``path.py (deleted) + 6 other module files deleted``. The summary is
        # not a verifiable location, while the explicit path before it is.
        normalized = _LOCATION_SUMMARY_SUFFIX.sub('', normalized).strip()
        named_lines = list(_LOCATION_NAMED_LINE.finditer(normalized))
        normalized = _LOCATION_ANNOTATION.sub('', normalized).strip()
        if named_lines and ', line' in normalized.lower():
            normalized = normalized[: normalized.lower().rfind(', line')].strip()
        line_match = _LOCATION_LINE.search(normalized)
        if line_match:
            start_line = int(line_match.group(1) or line_match.group(3))
            end_line = int(line_match.group(2) or line_match.group(4) or start_line)
            normalized = normalized[: line_match.start()].strip()
        if normalized.startswith(('a/', 'b/')):
            normalized = normalized[2:]
        if not normalized:
            continue
        if line_match:
            locations.append(ParsedLocation(normalized, start_line, end_line))
        elif not named_lines:
            locations.append(ParsedLocation(normalized, None, None))
        for match in named_lines:
            start = int(match.group(1))
            locations.append(ParsedLocation(normalized, start, int(match.group(2) or start)))
    return locations


def validate_report(  # ruff: ignore[complex-structure]
    task: CodeReviewInput,
    result: AgentResult,
    *,
    loaded_rule_paths: set[str],
) -> None:
    if result.report.commit_sha != task.commit_sha:
        raise ValueError('Review report commit_sha does not match the task')

    changed_ranges = _changed_line_ranges(task.diff)
    reviewed_paths = {item.path for item in result.report.reviewed_files}
    reviewed_ranges: dict[str, list[tuple[int, int]]] = {}
    for item in result.report.reviewed_files:
        for line_range in item.line_ranges:
            value = line_range.get('new_lines', '')
            if not value:
                continue
            start, _, end = value.partition('-')
            reviewed_ranges.setdefault(item.path, []).append((int(start), int(end or start)))
    for suggestion in result.report.suggestions:
        locations = _parse_locations(suggestion.code_location)
        if not locations or any(location.path not in changed_ranges for location in locations):
            raise ValueError(f'Review location is outside the supplied diff: {suggestion.code_location}')
        if reviewed_paths and any(location.path not in reviewed_paths for location in locations):
            raise ValueError(f'Review location is outside the reviewed scope: {suggestion.code_location}')
        for location in locations:
            if location.start_line is None:
                continue
            if not _overlaps_any(location.start_line, location.end_line, changed_ranges[location.path]):
                raise ValueError(f'Review line is outside the supplied diff: {suggestion.code_location}')
            if reviewed_ranges.get(location.path) and not _overlaps_any(
                location.start_line, location.end_line, reviewed_ranges[location.path]
            ):
                raise ValueError(f'Review line is outside the reviewed scope: {suggestion.code_location}')

        cited_paths = set(_RULE_PATH.findall(f'{suggestion.rule}\n{suggestion.evidence}'))
        if any(path not in loaded_rule_paths for path in cited_paths):
            raise ValueError('Review evidence cites a rule that was not loaded for this task')
