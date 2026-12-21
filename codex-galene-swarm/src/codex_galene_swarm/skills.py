"""Pinned, bounded Codecraft excerpts for task-selected worker guidance."""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from functools import lru_cache
from importlib.resources import files


MAX_EXCERPT_CHARS = 4000
ROOT_SKILLS = {"refactor-detect", "patterns-detect"}


@dataclass(frozen=True)
class SkillReference:
    skill_id: str
    catalog_item: str
    text: str
    source: str
    commit: str
    file_sha256: str
    excerpt_sha256: str

    def evidence(self) -> dict[str, str | int]:
        return {
            "skill_id": self.skill_id,
            "catalog_item": self.catalog_item,
            "source": self.source,
            "commit": self.commit,
            "file_sha256": self.file_sha256,
            "excerpt_sha256": self.excerpt_sha256,
            "excerpt_chars": len(self.text),
        }


@lru_cache(maxsize=1)
def _manifest() -> dict:
    root = files("codex_galene_swarm").joinpath("skill_catalog")
    manifest = json.loads(root.joinpath("manifest.json").read_text(encoding="utf-8"))
    license_digest = hashlib.sha256(root.joinpath("LICENSE").read_bytes()).hexdigest()
    if license_digest != manifest["license_sha256"]:
        raise RuntimeError("Pinned skill license failed integrity check")
    return manifest


def resolve_skill(skill_id: str, catalog_item: str) -> SkillReference:
    manifest = _manifest()
    expected = manifest["files"].get(skill_id)
    if expected is None:
        raise ValueError(f"Unknown skill_id: {skill_id}")
    if skill_id in ROOT_SKILLS:
        raise ValueError("Router skills are for Codex selection, not worker tasks")
    root = files("codex_galene_swarm").joinpath("skill_catalog")
    raw = root.joinpath(f"{skill_id}.md").read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != expected:
        raise RuntimeError(f"Pinned skill failed integrity check: {skill_id}")
    source = raw.decode("utf-8")
    headings = list(re.finditer(r"(?m)^### ([^\r\n]+)\s*$", source))
    matches = [index for index, heading in enumerate(headings) if heading.group(1).strip() == catalog_item]
    if len(matches) != 1:
        raise ValueError(f"Unknown catalog_item for {skill_id}: {catalog_item}")
    index = matches[0]
    start = headings[index].start()
    next_heading = re.search(r"(?m)^#{2,3} ", source[headings[index].end() :])
    end = headings[index].end() + next_heading.start() if next_heading else len(source)
    excerpt = source[start:end].strip()
    if not excerpt or len(excerpt) > MAX_EXCERPT_CHARS:
        raise ValueError(f"Skill excerpt exceeds {MAX_EXCERPT_CHARS} characters")
    return SkillReference(
        skill_id=skill_id,
        catalog_item=catalog_item,
        text=excerpt,
        source=manifest["source"],
        commit=manifest["commit"],
        file_sha256=digest,
        excerpt_sha256=hashlib.sha256(excerpt.encode("utf-8")).hexdigest(),
    )
