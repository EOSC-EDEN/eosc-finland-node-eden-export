"""Tests for DCAT → EEN Service Bundle conversion."""

from src.converter import convert_record, slugify, _extract_tagline, _extract_alternative_identifiers
from src.models import AlternativeIdentifier


DEFAULT_CONFIG = {
    "service_id_prefix": "fi-node:eden",
    "defaults": {
        "trl": "trl-9",
        "target_users": ["target_user-researchers"],
        "order_type": "order_type-open_access",
        "language_availabilities": ["EN"],
        "scientific_domains": [{"scientificDomain": "scientific_domain-other"}],
        "categories": [{"category": "category-aggregators_and_integrators-services"}],
    },
}


# A rich record similar to DANS - Social Sciences
RICH_RECORD = {
    "repo_uri": "https://dans.knaw.nl/nl/social-sciences-and-humanities/",
    "primary_source": {
        "@type": ["dcat:Catalog", "foaf:Project"],
        "dct:title": "EASY",
        "dct:identifier": [
            "r3d100010214",
            "https://easy.dans.knaw.nl/ui/home",
            "10.25504/FAIRsharing.w55kwn",
        ],
        "dct:publisher": [
            {"@type": "foaf:Agent", "foaf:name": "DANS", "vcard:country": "Netherlands (the)"},
        ],
        "dct:description": "EASY has been replaced by the DANS Data Stations. Data from EASY can be discovered and accessed through the Data Stations.",
        "dct:contactPoint": {
            "@type": "vcard:Kind",
            "vcard:hasEmail": "info@dans.knaw.nl",
        },
        "dcat:keyword": [
            "social sciences",
            "humanities",
            "archaeology",
        ],
        "dct:language": "en",
        "@id": "https://dans.knaw.nl/nl/social-sciences-and-humanities/",
    },
    "services": [],
    "source_file": "DANS_-_Social_Sciences.json",
}


# A sparse record similar to 4TU.ResearchData
SPARSE_RECORD = {
    "repo_uri": "https://data.4tu.nl/",
    "primary_source": {
        "@type": ["dcat:Catalog", "foaf:Project"],
        "dct:identifier": "https://data.4tu.nl/",
        "dct:publisher": [],
        "dcat:keyword": [],
        "@id": "https://data.4tu.nl/",
    },
    "services": [],
    "source_file": "4TUResearchData.json",
}


class TestSlugify:
    def test_basic(self):
        assert slugify("PANGAEA") == "pangaea"

    def test_spaces(self):
        assert slugify("DANS - Social Sciences") == "dans---social-sciences" or slugify("DANS - Social Sciences") == "dans-social-sciences"

    def test_special_chars(self):
        assert slugify("4TU.ResearchData") == "4turesearchdata"


class TestExtractTagline:
    def test_short_description(self):
        assert _extract_tagline("A short desc.") == "A short desc"

    def test_long_description(self):
        long_desc = "A" * 100 + ". Second sentence."
        tagline = _extract_tagline(long_desc)
        assert tagline is not None
        assert len(tagline) <= 80

    def test_empty(self):
        assert _extract_tagline("") is None


class TestExtractAlternativeIdentifiers:
    def test_re3data_id(self):
        ps = {"dct:identifier": ["r3d100010214"]}
        result = _extract_alternative_identifiers(ps)
        assert result is not None
        assert result[0].type == "re3data"

    def test_doi(self):
        ps = {"dct:identifier": ["10.25504/FAIRsharing.w55kwn"]}
        result = _extract_alternative_identifiers(ps)
        assert result is not None
        assert result[0].type == "doi"

    def test_mixed(self):
        ps = {"dct:identifier": ["r3d100010214", "https://example.com", "10.1234/test"]}
        result = _extract_alternative_identifiers(ps)
        assert result is not None
        assert len(result) == 3

    def test_empty(self):
        ps = {"dct:identifier": []}
        assert _extract_alternative_identifiers(ps) is None


class TestConvertRichRecord:
    def test_required_fields(self):
        bundle = convert_record(RICH_RECORD, DEFAULT_CONFIG)
        assert bundle is not None
        svc = bundle.service
        assert svc.name == "EASY"
        assert svc.webpage == "https://dans.knaw.nl/nl/social-sciences-and-humanities/"
        assert "EASY" in svc.description or "DANS" in svc.description
        assert len(svc.scientificDomains) > 0
        assert len(svc.categories) > 0
        assert len(svc.targetUsers) > 0
        assert svc.trl == "trl-9"
        assert svc.orderType.startswith("order_type-")

    def test_optional_fields(self):
        bundle = convert_record(RICH_RECORD, DEFAULT_CONFIG)
        svc = bundle.service
        assert svc.helpdeskEmail == "info@dans.knaw.nl"
        assert svc.tags == ["social sciences", "humanities", "archaeology"]
        assert svc.alternativeIdentifiers is not None
        assert len(svc.alternativeIdentifiers) == 3
        assert svc.languageAvailabilities == ["EN"]

    def test_id_format(self):
        bundle = convert_record(RICH_RECORD, DEFAULT_CONFIG)
        assert bundle.id.startswith("fi-node:eden:")
        assert bundle.id == bundle.service.id


class TestConvertSparseRecord:
    def test_fallback_name(self):
        bundle = convert_record(SPARSE_RECORD, DEFAULT_CONFIG)
        assert bundle is not None
        # Should fall back to domain name
        assert "data.4tu.nl" in bundle.service.name

    def test_fallback_description(self):
        bundle = convert_record(SPARSE_RECORD, DEFAULT_CONFIG)
        assert "Research data repository" in bundle.service.description

    def test_defaults_applied(self):
        bundle = convert_record(SPARSE_RECORD, DEFAULT_CONFIG)
        svc = bundle.service
        assert svc.trl == "trl-9"
        assert svc.orderType == "order_type-open_access"
        assert svc.languageAvailabilities == ["EN"]
        assert svc.targetUsers == ["target_user-researchers"]
