"""Convert DCAT CatalogRecord to EEN Service Bundle format."""

import re
from typing import Any
from urllib.parse import urlparse

from .models import (
    AlternativeIdentifier,
    Category,
    ScientificDomain,
    Service,
    ServiceBundle,
)


# Access rights → order type mapping
ACCESS_RIGHTS_TO_ORDER_TYPE = {
    "public": "order_type-fully_open_access",
    "open": "order_type-open_access",
    "restricted": "order_type-order_required",
    "non-public": "order_type-order_required",
}

# Access rights → access mode mapping
ACCESS_RIGHTS_TO_ACCESS_MODE = {
    "public": "access_mode-free",
    "open": "access_mode-free",
    "restricted": "access_mode-free_conditionally",
    "non-public": "access_mode-free_conditionally",
}


def slugify(text: str) -> str:
    """Convert text to a URL-safe slug."""
    text = text.lower().strip()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[\s_]+", "-", text)
    return re.sub(r"-+", "-", text).strip("-")


def _extract_title(primary_source: dict[str, Any], repo_uri: str) -> str:
    """Extract title from DCAT record, falling back to URL domain."""
    title = primary_source.get("dct:title", "")
    if title:
        return title
    # Fallback: derive from URL
    parsed = urlparse(repo_uri)
    return parsed.hostname or repo_uri


def _extract_description(primary_source: dict[str, Any], name: str) -> str:
    """Extract description, with fallback."""
    desc = primary_source.get("dct:description", "")
    if desc:
        return desc
    return f"Research data repository: {name}"


def _extract_tagline(description: str) -> str | None:
    """Extract first sentence of description, max 80 chars."""
    if not description:
        return None
    # Take first sentence
    first_sentence = re.split(r"[.!?]", description)[0].strip()
    if len(first_sentence) > 80:
        return first_sentence[:77] + "..."
    return first_sentence if first_sentence else None


def _extract_alternative_identifiers(
    primary_source: dict[str, Any],
) -> list[AlternativeIdentifier] | None:
    """Extract and classify identifiers from dct:identifier."""
    identifiers = primary_source.get("dct:identifier", [])
    if isinstance(identifiers, str):
        identifiers = [identifiers]

    alt_ids = []
    for ident in identifiers:
        if not isinstance(ident, str):
            continue
        if ident.startswith("r3d"):
            alt_ids.append(AlternativeIdentifier(type="re3data", value=ident))
        elif "doi.org" in ident or ident.startswith("10."):
            alt_ids.append(AlternativeIdentifier(type="doi", value=ident))
        elif "fairsharing" in ident.lower():
            alt_ids.append(AlternativeIdentifier(type="FAIRSharing", value=ident))
        elif ident.startswith("http"):
            alt_ids.append(AlternativeIdentifier(type="url", value=ident))

    return alt_ids if alt_ids else None


def _extract_language(primary_source: dict[str, Any]) -> list[str] | None:
    """Extract language codes, normalizing to ISO 639-1 uppercase."""
    lang = primary_source.get("dct:language", [])
    if isinstance(lang, str):
        lang = [lang]
    if not lang:
        return None
    return [l.upper()[:2] for l in lang if isinstance(l, str)]


def _extract_email(primary_source: dict[str, Any]) -> str | None:
    """Extract email from dct:contactPoint."""
    contact = primary_source.get("dct:contactPoint", {})
    if isinstance(contact, dict):
        email = contact.get("vcard:hasEmail", "")
        if email:
            return email.replace("mailto:", "")
    return None


def _extract_tags(primary_source: dict[str, Any]) -> list[str] | None:
    """Extract keywords as tags."""
    keywords = primary_source.get("dcat:keyword", [])
    if isinstance(keywords, str):
        keywords = [keywords]
    return keywords if keywords else None


def _extract_access_rights(primary_source: dict[str, Any]) -> str | None:
    """Extract access rights value."""
    return primary_source.get("dcat:accessRights")


def _extract_license_url(primary_source: dict[str, Any]) -> str | None:
    """Extract license as terms of use URL if it looks like a URL."""
    license_val = primary_source.get("dct:license", "")
    if isinstance(license_val, str) and license_val.startswith("http"):
        return license_val
    return None


def _extract_access_policy(primary_source: dict[str, Any]) -> str | None:
    """Extract first policy URL from dct:conformsTo."""
    conforms = primary_source.get("dct:conformsTo", [])
    if isinstance(conforms, dict):
        conforms = [conforms]
    for policy in conforms:
        if isinstance(policy, dict):
            policy_id = policy.get("@id", "")
            if policy_id.startswith("http"):
                return policy_id
    return None


def convert_record(
    record: dict[str, Any],
    config: dict[str, Any],
) -> ServiceBundle | None:
    """Convert a single DCAT harvester record to an EEN ServiceBundle.

    Args:
        record: Dict with keys repo_uri, primary_source, services.
        config: Loaded config.yaml dict with defaults and service_id_prefix.

    Returns:
        ServiceBundle or None if conversion fails.
    """
    ps = record["primary_source"]
    repo_uri = record["repo_uri"]
    defaults = config.get("defaults", {})
    prefix = config.get("service_id_prefix", "fi-node:eden")

    name = _extract_title(ps, repo_uri)
    description = _extract_description(ps, name)
    service_id = f"{prefix}:{slugify(name)}"

    # Map access rights
    access_rights = _extract_access_rights(ps)
    order_type = (
        ACCESS_RIGHTS_TO_ORDER_TYPE.get(access_rights, defaults.get("order_type", "order_type-open_access"))
        if access_rights
        else defaults.get("order_type", "order_type-open_access")
    )
    access_modes = None
    if access_rights:
        mode = ACCESS_RIGHTS_TO_ACCESS_MODE.get(access_rights)
        if mode:
            access_modes = [mode]

    # Language
    language = _extract_language(ps) or defaults.get("language_availabilities", ["EN"])

    # Scientific domains and categories from defaults (enrichment overrides later)
    sci_domains = [ScientificDomain(**d) for d in defaults.get("scientific_domains", [{"scientificDomain": "scientific_domain-other"}])]
    categories = [Category(**c) for c in defaults.get("categories", [{"category": "category-other"}])]
    target_users = defaults.get("target_users", ["target_user-researchers"])
    trl = defaults.get("trl", "trl-9")

    service = Service(
        id=service_id,
        name=name,
        webpage=repo_uri or ps.get("@id", ""),
        description=description,
        scientificDomains=sci_domains,
        categories=categories,
        targetUsers=target_users,
        languageAvailabilities=language,
        trl=trl,
        orderType=order_type,
        alternativeIdentifiers=_extract_alternative_identifiers(ps),
        tagline=_extract_tagline(description),
        accessModes=access_modes,
        tags=_extract_tags(ps),
        helpdeskEmail=_extract_email(ps),
        securityContactEmail=_extract_email(ps),
        termsOfUse=_extract_license_url(ps),
        accessPolicy=_extract_access_policy(ps),
    )

    return ServiceBundle(id=service_id, service=service)


def convert_all(
    records: list[dict[str, Any]],
    config: dict[str, Any],
) -> list[ServiceBundle]:
    """Convert all harvester records to ServiceBundles."""
    bundles = []
    for record in records:
        bundle = convert_record(record, config)
        if bundle:
            bundles.append(bundle)
    return bundles
