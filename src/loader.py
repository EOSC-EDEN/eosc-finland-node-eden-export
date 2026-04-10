"""Load and parse harvester JSON output files from wp2-repo-harvester."""

import json
import logging
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


def load_harvester_output(output_dir: str) -> list[dict[str, Any]]:
    """Load all valid harvested repository JSON files from the output directory.

    Returns a list of dicts, each with keys: repo_uri, primary_source, services.
    Skips files with empty metadata or summary files.
    """
    path = Path(output_dir)
    if not path.is_dir():
        logger.error("Harvester output directory not found: %s", output_dir)
        return []

    records = []
    for json_file in sorted(path.glob("*.json")):
        if json_file.name.startswith("_"):
            continue

        try:
            data = json.loads(json_file.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError) as e:
            logger.warning("Failed to parse %s: %s", json_file.name, e)
            continue

        metadata = data.get("metadata", {})
        if not metadata:
            logger.debug("Skipping %s: empty metadata", json_file.name)
            continue

        # All valid harvester files use prov:hadPrimarySource
        primary_source = metadata.get("prov:hadPrimarySource", {})
        if not primary_source:
            logger.debug("Skipping %s: no prov:hadPrimarySource", json_file.name)
            continue

        records.append({
            "repo_uri": data.get("repoURI", ""),
            "primary_source": primary_source,
            "services": data.get("services", []),
            "source_file": json_file.name,
        })

    logger.info("Loaded %d valid records from %s", len(records), output_dir)
    return records
