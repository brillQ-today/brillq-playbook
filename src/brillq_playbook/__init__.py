"""brillQ Playbook: Agent Skills for building agent systems, an installer, a validator and an eval benchmark."""

from .benchmark import collect, summarize
from .frontmatter import parse
from .install import Skill, bundled, get, install, status, target_dir
from .validate import Issue, Report, validate, validate_skill

__version__ = "0.1.0"

__all__ = [
    "Issue",
    "Report",
    "Skill",
    "__version__",
    "bundled",
    "collect",
    "get",
    "install",
    "parse",
    "status",
    "summarize",
    "target_dir",
    "validate",
    "validate_skill",
]
