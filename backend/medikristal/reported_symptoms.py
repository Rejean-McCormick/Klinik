"""Patient-declared findings, kept separate from simulated evidence."""
from functools import lru_cache
import json
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StrictInt, StringConstraints

from .config import load_settings
from .errors import DomainError

Code = Annotated[str, StringConstraints(min_length=1, max_length=40)]


class Report(BaseModel):
    model_config = ConfigDict(extra="forbid")
    region: Code | None = None
    symptom: Code
    qualifier: Code | None = None
    intensity: Annotated[StrictInt, Field(ge=1, le=4)] | None = None


@lru_cache(maxsize=1)
def catalogue():
    return json.loads((load_settings().frontend_dir / "reported-symptoms.json").read_text(encoding="utf-8"))


def capture(reports, previous):
    definitions = catalogue()
    old_by_key = {(item["region"], item["symptom"]): item for item in previous}
    saved = {}
    for item in reports:
        key = (item.region, item.symptom)
        terms = definitions["localized" if item.region else "general"]
        term = terms.get(item.symptom)
        region_label = definitions["regions"].get(item.region)
        if not term or (item.region and not region_label):
            raise DomainError("unknown_reported_symptom", 422, "Cette zone ou ce symptôme est indisponible.")
        qualifier_label = term.get("qualifiers", {}).get(item.qualifier)
        if item.qualifier is not None and qualifier_label is None:
            raise DomainError("invalid_symptom_qualifier", 422, "Cette précision ne correspond pas au symptôme.")
        if key in saved:
            raise DomainError("duplicate_reported_symptom", 422, "Ce symptôme est déjà présent pour cette zone.")
        raw = item.model_dump()
        old = old_by_key.get(key)
        if old and all(old[field] == value for field, value in raw.items()):
            saved[key] = old
        else:
            saved[key] = {**raw, "label": term["label"], "region_label": region_label,
                          "qualifier_label": qualifier_label, "origin": "reported",
                          "scale": definitions["scale"]["id"], "catalog_version": definitions["version"],
                          "intensity_label": definitions["scale"]["labels"].get(str(item.intensity))}
    return list(saved.values())
