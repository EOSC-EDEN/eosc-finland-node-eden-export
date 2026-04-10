"""Apply manual enrichment overrides from CSV to converted ServiceBundles."""

import csv
import logging
from pathlib import Path
from typing import Any

from .models import Category, ScientificDomain, ServiceBundle

logger = logging.getLogger(__name__)


def load_enrichment(csv_path: str) -> dict[str, dict[str, str]]:
    """Load enrichment CSV, keyed by repo name (lowercase).

    Returns a dict mapping lowercase repo name → dict of override fields.
    """
    path = Path(csv_path)
    if not path.is_file():
        logger.warning("Enrichment CSV not found: %s", csv_path)
        return {}

    enrichment = {}
    with open(path, encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            name = row.get("name", "").strip()
            if name:
                enrichment[name.lower()] = {
                    k: v.strip() for k, v in row.items() if v and v.strip()
                }

    logger.info("Loaded enrichment for %d repos", len(enrichment))
    return enrichment


def _parse_csv_list(value: str) -> list[str]:
    """Parse a semicolon-separated value into a list."""
    return [v.strip() for v in value.split(";") if v.strip()]


def apply_enrichment(
    bundles: list[ServiceBundle],
    enrichment: dict[str, dict[str, str]],
) -> list[ServiceBundle]:
    """Apply enrichment overrides to converted ServiceBundles.

    Modifies bundles in place and returns the list.
    """
    for bundle in bundles:
        svc = bundle.service
        overrides = enrichment.get(svc.name.lower(), {})
        if not overrides:
            continue

        if "abbreviation" in overrides:
            svc.abbreviation = overrides["abbreviation"]
        if "tagline" in overrides:
            svc.tagline = overrides["tagline"]
        if "logo" in overrides:
            svc.logo = overrides["logo"]
        if "description_override" in overrides:
            svc.description = overrides["description_override"]
        if "helpdesk_email" in overrides:
            svc.helpdeskEmail = overrides["helpdesk_email"]
        if "security_contact_email" in overrides:
            svc.securityContactEmail = overrides["security_contact_email"]
        if "user_manual" in overrides:
            svc.userManual = overrides["user_manual"]
        if "privacy_policy" in overrides:
            svc.privacyPolicy = overrides["privacy_policy"]
        if "terms_of_use" in overrides:
            svc.termsOfUse = overrides["terms_of_use"]
        if "trl" in overrides:
            svc.trl = overrides["trl"]
        if "order_type" in overrides:
            svc.orderType = overrides["order_type"]

        if "scientific_domains" in overrides:
            domains = _parse_csv_list(overrides["scientific_domains"])
            if domains:
                svc.scientificDomains = [ScientificDomain(scientificDomain=d) for d in domains]

        if "categories" in overrides:
            cats = _parse_csv_list(overrides["categories"])
            if cats:
                svc.categories = [Category(category=c) for c in cats]

        if "target_users" in overrides:
            users = _parse_csv_list(overrides["target_users"])
            if users:
                svc.targetUsers = users

        if "language_availabilities" in overrides:
            langs = _parse_csv_list(overrides["language_availabilities"])
            if langs:
                svc.languageAvailabilities = langs

    return bundles
