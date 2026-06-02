from fastapi import APIRouter

from app.api.routes import annotation, audit, auth, datasets, demo, evaluation_runs, exports, gold, rubrics

api_router = APIRouter()
api_router.include_router(demo.router, tags=["demo"])
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(datasets.router, prefix="/datasets", tags=["datasets"])
api_router.include_router(rubrics.router, prefix="/rubrics", tags=["rubrics"])
api_router.include_router(evaluation_runs.router, prefix="/runs", tags=["runs"])
api_router.include_router(exports.router, prefix="/runs", tags=["exports"])
api_router.include_router(annotation.router, prefix="/annotation", tags=["annotation"])
api_router.include_router(audit.router, prefix="/audit", tags=["audit"])
api_router.include_router(gold.router, prefix="/gold-items", tags=["gold"])
