from __future__ import annotations

import io
import json
from dataclasses import dataclass
from typing import Any

import pandas as pd


@dataclass(slots=True)
class ParsedDataset:
    source_format: str
    items: list[dict[str, Any]]
    field_summary: dict[str, str]


class DatasetParserService:
    def parse_bytes(self, *, filename: str, content: bytes) -> ParsedDataset:
        suffix = filename.rsplit('.', 1)[-1].lower()
        if suffix == 'csv':
            frame = pd.read_csv(io.BytesIO(content))
            return self._from_frame('csv', frame)
        if suffix == 'jsonl':
            rows = [json.loads(line) for line in content.decode('utf-8').splitlines() if line.strip()]
            return self._from_records('jsonl', rows)
        if suffix == 'parquet':
            frame = pd.read_parquet(io.BytesIO(content))
            return self._from_frame('parquet', frame)
        raise ValueError(f'Unsupported dataset format: {suffix}')

    def _from_frame(self, source_format: str, frame: pd.DataFrame) -> ParsedDataset:
        rows = frame.fillna('').to_dict(orient='records')
        return self._from_records(source_format, rows)

    def _from_records(self, source_format: str, rows: list[dict[str, Any]]) -> ParsedDataset:
        normalized = [self._normalize_row(index, row) for index, row in enumerate(rows)]
        field_summary = {
            'input': 'primary prompt or user input',
            'output': 'model response under evaluation',
            'reference': 'reference answer if provided',
            'metadata': 'metadata and slice fields',
            'trace': 'trace or structured evidence',
        }
        return ParsedDataset(source_format=source_format, items=normalized, field_summary=field_summary)

    def _normalize_row(self, index: int, row: dict[str, Any]) -> dict[str, Any]:
        metadata = row.get('metadata')
        if isinstance(metadata, str):
            metadata = {'raw': metadata}
        elif metadata is None:
            metadata = {}
        trace = row.get('trace')
        if isinstance(trace, str):
            trace = {'raw': trace}
        return {
            'id': row.get('id') or row.get('external_id') or f'row-{index + 1:04d}',
            'input': str(row.get('input') or row.get('prompt') or ''),
            'output': str(row.get('output') or row.get('response') or ''),
            'reference': row.get('reference'),
            'metadata': metadata,
            'trace': trace,
            'tool_calls': row.get('tool_calls') or [],
        }
