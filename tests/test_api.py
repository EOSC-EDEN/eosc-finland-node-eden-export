"""Tests for the /services API endpoint."""

from unittest.mock import patch

from fastapi.testclient import TestClient

from src.models import Category, ScientificDomain, Service, ServiceBundle


def _make_bundle(name: str, desc: str = "A test service", tags: list[str] | None = None) -> ServiceBundle:
    svc = Service(
        id=f"fi-node:eden:{name.lower().replace(' ', '-')}",
        name=name,
        webpage=f"https://example.org/{name.lower()}",
        description=desc,
        scientificDomains=[ScientificDomain(scientificDomain="scientific_domain-other")],
        categories=[Category(category="category-other")],
        targetUsers=["target_user-researchers"],
        languageAvailabilities=["EN"],
        trl="trl-9",
        orderType="order_type-open_access",
        tags=tags,
    )
    return ServiceBundle(id=svc.id, service=svc)


MOCK_BUNDLES = [
    _make_bundle("Alpha Repository", tags=["biology"]),
    _make_bundle("Beta Archive", desc="Social science data archive", tags=["social"]),
    _make_bundle("Gamma Database", tags=["chemistry"]),
]


@patch("src.api._init_bundles", return_value=MOCK_BUNDLES)
def test_basic_list(mock_init):
    from src.api import app, startup
    import asyncio
    # Re-trigger startup with mocked bundles
    asyncio.get_event_loop().run_until_complete(startup())
    client = TestClient(app)

    response = client.get("/services?quantity=10")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 3
    assert data["from"] == 0
    assert data["to"] == 3
    assert len(data["results"]) == 3


@patch("src.api._init_bundles", return_value=MOCK_BUNDLES)
def test_pagination(mock_init):
    from src.api import app, startup
    import asyncio
    asyncio.get_event_loop().run_until_complete(startup())
    client = TestClient(app)

    response = client.get("/services?from=0&quantity=2")
    data = response.json()
    assert data["total"] == 3
    assert data["to"] == 2
    assert len(data["results"]) == 2

    response2 = client.get("/services?from=2&quantity=2")
    data2 = response2.json()
    assert len(data2["results"]) == 1


@patch("src.api._init_bundles", return_value=MOCK_BUNDLES)
def test_keyword_filter(mock_init):
    from src.api import app, startup
    import asyncio
    asyncio.get_event_loop().run_until_complete(startup())
    client = TestClient(app)

    response = client.get("/services?keyword=social")
    data = response.json()
    assert data["total"] == 1
    assert data["results"][0]["service"]["name"] == "Beta Archive"


@patch("src.api._init_bundles", return_value=MOCK_BUNDLES)
def test_sort_desc(mock_init):
    from src.api import app, startup
    import asyncio
    asyncio.get_event_loop().run_until_complete(startup())
    client = TestClient(app)

    response = client.get("/services?order=desc&sort=name")
    data = response.json()
    names = [r["service"]["name"] for r in data["results"]]
    assert names == ["Gamma Database", "Beta Archive", "Alpha Repository"]


@patch("src.api._init_bundles", return_value=MOCK_BUNDLES)
def test_response_format(mock_init):
    from src.api import app, startup
    import asyncio
    asyncio.get_event_loop().run_until_complete(startup())
    client = TestClient(app)

    response = client.get("/services?quantity=1")
    data = response.json()
    result = data["results"][0]
    # Check EEN ServiceBundle structure
    assert "id" in result
    assert "service" in result
    svc = result["service"]
    assert "name" in svc
    assert "webpage" in svc
    assert "description" in svc
    assert "scientificDomains" in svc
    assert "categories" in svc
    assert "targetUsers" in svc
    assert "languageAvailabilities" in svc
    assert "trl" in svc
    assert "orderType" in svc
