"""Pydantic models for the EOSC EU Node Service Bundle schema (Appendix B)."""

from pydantic import BaseModel, Field


class AlternativeIdentifier(BaseModel):
    type: str | None = None
    value: str | None = None


class ScientificDomain(BaseModel):
    scientificDomain: str


class Category(BaseModel):
    category: str


class Service(BaseModel):
    """EEN Service profile — all 22 fields from Appendix B."""

    # Required
    id: str
    name: str
    webpage: str
    description: str
    scientificDomains: list[ScientificDomain]
    categories: list[Category]
    targetUsers: list[str]
    languageAvailabilities: list[str]
    trl: str
    orderType: str

    # Optional
    alternativeIdentifiers: list[AlternativeIdentifier] | None = None
    abbreviation: str | None = None
    tagline: str | None = None
    logo: str | None = None
    accessModes: list[str] | None = None
    tags: list[str] | None = None
    helpdeskEmail: str | None = None
    securityContactEmail: str | None = None
    userManual: str | None = None
    termsOfUse: str | None = None
    privacyPolicy: str | None = None
    accessPolicy: str | None = None


class ServiceBundle(BaseModel):
    id: str
    service: Service


class ServiceListResponse(BaseModel):
    total: int
    from_: int = Field(alias="from")
    to: int
    results: list[ServiceBundle]

    model_config = {"populate_by_name": True}
