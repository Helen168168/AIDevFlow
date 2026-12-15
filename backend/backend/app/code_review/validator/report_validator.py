import re

from backend.app.code_review.schema.execution import AgentResult, CodeReviewInput

ARCHITECTURE_RULE_PATH = 'docs/architecture/框架代码逻辑说明.md'
_DIFF_PATH = re.compile(r'(?m)^diff --git a/(.+?) b/(.+?)$')
_LOCATION_SEPARATOR = re.compile(r'\s*(?:,|;|，|；|\n|\band\b)\s*', re.IGNORECASE)
_LOCATION_ANNOTATION = re.compile(r'\s+(?:\([^\r\n()]{1,80}\)|\[[^\r\n\[\]]{1,80}\])\s*$')
_LOCATION_LINE = re.compile(r'(?::L?\d+(?:-L?\d+)?|#L\d+(?:-L?\d+)?)$')
_RULE_PATH = re.compile(r'docs/[^\s,;，；)\]}><"\']+?\.md')


def _changed_paths(diff: str) -> set[str]:
    return {path for old_path, new_path in _DIFF_PATH.findall(diff) for path in (old_path, new_path)}


def _code_location_paths(code_location: str) -> list[str]:
    paths = []
    for location in _LOCATION_SEPARATOR.split(code_location):
        normalized = _LOCATION_ANNOTATION.sub('', location.strip().strip('`')).strip()
        normalized = _LOCATION_LINE.sub('', normalized).strip().strip('`')
        if normalized.startswith(('a/', 'b/')):
            normalized = normalized[2:]
        if normalized:
            paths.append(normalized)
    return paths


def validate_report(task: CodeReviewInput, result: AgentResult) -> None:
    if result.report.commit_sha != task.commit_sha:
        raise ValueError('Review report commit_sha does not match the task')
    matched_paths = {
        str(path)
        for call in result.tool_calls
        for path in call.get('matched_paths', [])
        if isinstance(path, str)
    }
    changed_paths = _changed_paths(task.diff)
    for suggestion in result.report.suggestions:
        file_paths = _code_location_paths(suggestion.code_location)
        if not file_paths or any(path not in changed_paths for path in file_paths):
            raise ValueError(f'Review location is outside the supplied diff: {suggestion.code_location}')
        cited_paths = set(_RULE_PATH.findall(suggestion.evidence))
        if any(path not in matched_paths | {ARCHITECTURE_RULE_PATH} for path in cited_paths):
            raise ValueError('Review evidence cites a project rule that was not returned by the search tool')
