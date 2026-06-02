# Import all model modules so SQLAlchemy metadata is populated.
from app.models import analytics as analytics
from app.models import core as core
from app.models import datasets as datasets
from app.models import evaluation as evaluation
from app.models import rubrics as rubrics

__all__ = ["analytics", "core", "datasets", "evaluation", "rubrics"]
