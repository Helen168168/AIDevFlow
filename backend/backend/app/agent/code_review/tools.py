import json
import time

from backend.app.agent.code_review.state import CodeReviewInput
from backend.core.conf import settings
from backend.core.path_conf import BASE_PATH


def get_pull_request_diff(task: CodeReviewInput) -> str:
    """Get the PR change already collected and persisted by the CI integration."""
    if not task.diff.strip():
        raise ValueError('PR diff is empty')
    return task.diff


class ProjectRuleSearch:
    """Search configured project-rule directories with bounded calls and output."""

    def __init__(self) -> None:
        self.calls: list[dict[str, object]] = []

    def search(self, query: str) -> str:
        started = time.perf_counter()
        if len(self.calls) >= settings.CODE_REVIEW_TOOL_MAX_CALLS:
            result = 'Tool call limit reached'
            self._record(query, [], result, started, succeeded=False)
            return result

        matches: list[dict[str, object]] = []
        query_lower = query.lower().strip()
        workspace = BASE_PATH.parent.resolve()
        for configured_path in settings.CODE_REVIEW_RULE_PATHS:
            root = (workspace / configured_path).resolve()
            if workspace not in root.parents and root != workspace:
                continue
            if not root.exists():
                continue
            for path in root.rglob('*.md'):
                for line_number, line in enumerate(path.read_text(encoding='utf-8').splitlines(), start=1):
                    if query_lower in line.lower():
                        matches.append({
                            'path': path.relative_to(workspace).as_posix(),
                            'line': line_number,
                            'snippet': line.strip(),
                        })

        result = json.dumps(matches, ensure_ascii=False)[: settings.CODE_REVIEW_TOOL_RESULT_MAX_CHARS]
        self._record(query, matches, result, started, succeeded=True)
        return result

    def _record(
        self,
        query: str,
        matches: list[dict[str, object]],
        result: str,
        started: float,
        *,
        succeeded: bool,
    ) -> None:
        self.calls.append({
            'tool': 'search_project_rules',
            'query': query,
            'matched_paths': sorted({str(match['path']) for match in matches}),
            'succeeded': succeeded,
            'result': result,
            'duration_ms': round((time.perf_counter() - started) * 1000),
        })
