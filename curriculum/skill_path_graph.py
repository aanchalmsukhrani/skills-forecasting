# curriculum/skill_path_graph.py

from __future__ import annotations
from typing import Dict, List

# 🔹 Manually curated prerequisite graph by skill name.
# You can extend this dict any time.
PREREQ_GRAPH: Dict[str, list[str]] = {
    "Python": [],
    "SQL": [],
    "Pandas": ["Python"],
    "Data Analysis": ["Python", "Pandas", "SQL"],
    "Machine Learning": ["Data Analysis"],
    "Deep Learning": ["Machine Learning"],
    "Generative AI": ["Deep Learning"],
    "Prompt Engineering": ["Generative AI"],
    "Marketing AI": ["Generative AI"],
    "Responsible AI": ["Generative AI"],
    "Data Visualization": ["Data Analysis"],
}


def _normalize_target(target: str) -> str | None:
    target = target.strip()
    if target in PREREQ_GRAPH:
        return target
    # case-insensitive fallback
    for name in PREREQ_GRAPH:
        if name.lower() == target.lower():
            return name
    return None


def compute_learning_path(target_skill: str) -> List[str]:
    """
    Returns an ordered list of prerequisite skills ending in `target_skill`.
    If the skill is unknown, returns [].
    """
    target = _normalize_target(target_skill)
    if target is None:
        return []

    visited: set[str] = set()
    path: list[str] = []

    def dfs(skill: str) -> None:
        if skill in visited:
            return
        visited.add(skill)
        for prereq in PREREQ_GRAPH.get(skill, []):
            dfs(prereq)
        path.append(skill)

    dfs(target)
    # `path` already has prerequisites first and target last
    return path
