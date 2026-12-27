"""Endfield scoring v1. No default templates, persistence or legacy imports."""

from .equipment import equipment
from .observation import adapt_operator, applicable, obj
from .picture import picture, skill_notes
from .presentation import present
from .training import training

__all__ = ["adapt_operator", "evaluate", "present", "picture", "skill_notes"]


def evaluate(observation, *, training_template=None, equipment_template=None):
    observation = obj(observation)
    data = obj(observation.get("operator"))
    t, e = [v if applicable(observation, obj(v)) else {}
            for v in (training_template, equipment_template)]
    binding = t or e
    return dict(game="endfield", name=binding.get("name"), route=binding.get("route"),
                form=binding.get("form"), observed_at=observation.get("observed_at"),
                version=binding.get("version"), source=binding.get("source"),
                training_revision=t.get("revision"), equipment_revision=e.get("revision"),
                training=training(data, t), equipment=equipment(data, e))
