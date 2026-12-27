"""NTE role scoring. No default template or account-dependent lookup."""

from .adapter import IDENTITY, adapt_role, mapping, safe_label
from .equipment import equipment
from .presentation import present
from .picture import marks, picture, skill_notes
from .training import training

__all__ = ["adapt_role", "evaluate", "present", "picture", "marks", "skill_notes"]


def evaluate(observation, *, training_template=None, equipment_template=None):
    obs = mapping(observation)
    train = training(obs, training_template)
    gear = equipment(obs, equipment_template)
    verified = training_template if train.get("revision") else equipment_template if gear["revision"] else {}
    return dict(game="nte", identity={k: obs.get(k) for k in IDENTITY},
                observed_at=obs.get("observed_at"), name=safe_label(verified.get("name")),
                training=train, equipment=gear)
