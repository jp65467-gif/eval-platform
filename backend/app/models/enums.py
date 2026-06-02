from enum import StrEnum


class DatasetFormat(StrEnum):
    csv = "csv"
    jsonl = "jsonl"
    parquet = "parquet"


class ScaleType(StrEnum):
    binary = "binary"
    ordinal_1_5 = "ordinal_1_5"
    pairwise_preference = "pairwise_preference"


class PresentationMode(StrEnum):
    pre_fill = "pre_fill"
    commit_first = "commit_first"
    blind = "blind"


class HumanReviewTier(StrEnum):
    standard = "standard"
    premium = "premium"
    internal = "internal"
    mock = "mock"


class RunStatus(StrEnum):
    draft = "draft"
    queued = "queued"
    running = "running"
    completed = "completed"
    failed = "failed"


class AnnotationStatus(StrEnum):
    pending = "pending"
    in_progress = "in_progress"
    submitted = "submitted"
    rejected = "rejected"
