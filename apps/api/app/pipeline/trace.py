from app.schemas import PipelineEvent


def event(stage: str, status: str, detail: str | None = None, score: float | None = None, latency_ms: int | None = None) -> PipelineEvent:
    return PipelineEvent(stage=stage, status=status, detail=detail, score=score, latency_ms=latency_ms)
