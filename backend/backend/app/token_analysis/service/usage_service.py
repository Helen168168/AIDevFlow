import json
import os

from datetime import datetime
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.token_analysis.model import TokenUsage
from backend.app.token_analysis.schema.usage import TokenAnalysisData, TokenCall
from backend.utils.timezone import timezone


class TokenUsageService:
    """Incrementally import Codex usage records and return the persisted view."""

    @staticmethod
    def _workspace_root() -> Path:
        configured = os.getenv('TOKEN_ANALYTICS_WORKSPACE_ROOT')
        # A configured path describes the host workspace recorded in Codex logs.
        # Resolving a Windows host path inside a Linux container corrupts it.
        return Path(configured) if configured else Path(__file__).resolve().parents[5]

    @staticmethod
    def _codex_home() -> Path:
        return Path(os.getenv('CODEX_HOME', Path.home() / '.codex'))

    @staticmethod
    def _path_key(value: str | Path) -> str:
        """Compare host paths consistently when the API runs in a Linux container."""
        return str(value).replace('\\', '/').rstrip('/').casefold()

    @staticmethod
    def _thread_names(codex_home: Path) -> dict[str, str]:
        result: dict[str, str] = {}
        index_path = codex_home / 'session_index.jsonl'
        if not index_path.exists():
            return result
        for line in index_path.read_text(encoding='utf-8').splitlines():
            try:
                item = json.loads(line)
                if item.get('id') and item.get('thread_name'):
                    result[item['id']] = item['thread_name']
            except (json.JSONDecodeError, OSError):
                continue
        return result

    def _collect(self) -> list[dict[str, object]]:
        workspace = self._workspace_root()
        workspace_name = self._path_key(workspace).rsplit('/', 1)[-1]
        codex_home = self._codex_home()
        names = self._thread_names(codex_home)
        collected: list[dict[str, object]] = []
        for session_path in (codex_home / 'sessions').glob('**/*.jsonl'):
            try:
                records = []
                cwd = ''
                for line in session_path.read_text(encoding='utf-8').splitlines():
                    try:
                        record = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    records.append(record)
                    if record.get('type') == 'session_meta':
                        cwd = str(record.get('payload', {}).get('cwd', ''))
                if not cwd or self._path_key(cwd) != self._path_key(workspace):
                    continue
                for record in records:
                    if record.get('type') != 'token_usage_record':
                        continue
                    payload = record.get('payload') or {}
                    usage = payload.get('usage')
                    call_id = payload.get('response_id')
                    if not call_id or not isinstance(usage, dict):
                        continue
                    occurred_at = datetime.fromisoformat(record['timestamp'])
                    collected.append({
                        'provider_call_id': call_id,
                        'project_id': workspace_name,
                        'project_name': workspace_name,
                        'task_id': payload.get('turn_id'),
                        'task_name': names.get(payload.get('thread_id', ''))
                        or names.get(payload.get('session_id', '')),
                        'model': payload.get('model') or '未知',
                        'input_tokens': usage.get('input_tokens'),
                        'output_tokens': usage.get('output_tokens'),
                        'cached_input_tokens': usage.get('cached_input_tokens'),
                        'cache_included_in_input': True,
                        'occurred_at': occurred_at,
                    })
            except OSError:
                continue
        return collected

    async def sync_and_get(self, db: AsyncSession) -> TokenAnalysisData:
        collected = self._collect()
        unique = {str(item['provider_call_id']): item for item in collected}
        if unique:
            existing_ids = set(await db.scalars(
                select(TokenUsage.provider_call_id).where(TokenUsage.provider_call_id.in_(unique))
            ))
            created_time = timezone.now()
            new_records = [
                {**record, 'created_time': created_time}
                for call_id, record in unique.items()
                if call_id not in existing_ids
            ]
            if new_records:
                # Usage records are immutable. Avoid rewriting the entire history on every
                # 15-second dashboard refresh; the conflict clause only protects concurrent syncs.
                statement = insert(TokenUsage).values(new_records).on_conflict_do_nothing(
                    index_elements=['provider_call_id'],
                )
                await db.execute(statement)
                await db.commit()
        rows = (await db.scalars(select(TokenUsage).order_by(TokenUsage.occurred_at.desc()))).all()
        calls = [TokenCall(
            id=row.provider_call_id, provider_call_id=row.provider_call_id,
            project_id=row.project_id, project_name=row.project_name,
            task_id=row.task_id, task_name=row.task_name, model=row.model,
            input_tokens=row.input_tokens, output_tokens=row.output_tokens,
            cached_input_tokens=row.cached_input_tokens,
            cache_included_in_input=row.cache_included_in_input, strategy=row.strategy,
            experiment_id=row.experiment_id, retry_of=row.retry_of,
            duration_seconds=row.duration_seconds, created_at=row.occurred_at,
        ) for row in rows]
        return TokenAnalysisData(
            generated_at=timezone.now(), imported_count=len(collected),
            duplicate_count=len(collected) - len(unique), calls=calls,
        )


token_usage_service = TokenUsageService()
