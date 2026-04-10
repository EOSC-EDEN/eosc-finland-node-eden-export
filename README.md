# eosc-finland-node-eden-export

Converts [EDEN harvester](https://github.com/EOSC-EDEN/wp2-repo-harvester) DCAT JSON-LD output to the [EOSC EU Node Service Bundle](https://eosc-service-profile.readthedocs.io/en/5.0/) format for the Finnish EOSC Node catalog.

## Architecture

```
wp2-repo-harvester          eosc-finland-node-eden-export        EOSC EU Node
┌──────────────────┐       ┌──────────────────────────────┐     ┌──────────────┐
│                  │       │                              │     │              │
│  Harvest repos   │──────>│  Load JSON    ─> Convert     │     │  Resource    │
│  Output: DCAT    │ JSON  │  Enrich (CSV) ─> Serve API   │────>│  Catalogue   │
│  JSON-LD files   │ files │                              │ GET │  (harvests   │
│                  │       │  GET /services?quantity=50    │/svc │   /services) │
└──────────────────┘       └──────────────────────────────┘     └──────────────┘
   output/*.json              config.yaml + enrichment.csv
```

## Pipeline

1. **Loader** reads `output/*.json` from wp2-repo-harvester
2. **Converter** maps DCAT CatalogRecord fields to EEN Service Bundle schema
3. **Enrichment** applies manual overrides from `enrichment.csv` for fields the harvester doesn't provide (logos, scientific domains, categories, etc.)
4. **API** serves `GET /services` with pagination, keyword search, and sorting -- per [EEN Appendix A](https://zenodo.org/records/18622838)

## Field mapping

| EEN Field (required) | DCAT Source | Fallback |
|---|---|---|
| `name` | `dct:title` | URL domain |
| `webpage` | `repoURI` | -- |
| `description` | `dct:description` | "Research data repository: {name}" |
| `scientificDomains` | enrichment.csv | `scientific_domain-other` |
| `categories` | enrichment.csv | `category-aggregators_and_integrators-services` |
| `targetUsers` | enrichment.csv | `target_user-researchers` |
| `languageAvailabilities` | `dct:language` | `EN` |
| `trl` | enrichment.csv | `trl-9` |
| `orderType` | `dcat:accessRights` | `order_type-open_access` |
| `tags` | `dcat:keyword[]` | -- |
| `helpdeskEmail` | `dct:contactPoint.vcard:hasEmail` | -- |
| `alternativeIdentifiers` | `dct:identifier[]` | -- |

## Setup

```bash
# Install
pip install -e ".[dev]"

# Configure harvester output path
# Edit config.yaml: harvester_output_path

# Run
uvicorn src.api:app --port 8080

# Test
pytest
```

## Enrichment

Edit `enrichment.csv` to add manual overrides for repos where the harvester output is incomplete. Multi-value fields use `;` as separator:

```csv
name,abbreviation,scientific_domains,categories,...
PANGAEA,PANGAEA,scientific_domain-natural_sciences,category-data,...
```

## Docker

```bash
docker build -t eosc-finland-eden-export .
docker run -p 8080:8080 -v /path/to/harvester/output:/data eosc-finland-eden-export
```

## Controlled vocabularies

The `vocabularies/` directory contains the EOSC EU Node controlled vocabulary JSON files for reference:
- `scientific_domain.json` -- Scientific domains
- `category.json` -- Service categories
- `target_user.json` -- Target user types
- `order_type.json` -- Order types
- `access_mode.json` -- Access modes
- `trl.json` -- Technology Readiness Levels

Source: [EOSC-Lot-1/een-resource-catalogue-docs](https://github.com/EOSC-Lot-1/een-resource-catalogue-docs)

## References

- [EEN Resource Catalogue registration guide (Zenodo)](https://zenodo.org/records/18622838)
- [EOSC Service Profile 5.0](https://eosc-service-profile.readthedocs.io/en/5.0/)
- [EDEN Harvester](https://github.com/EOSC-EDEN/wp2-repo-harvester)
- [CSC Finnish Node catalog](https://github.com/CSCfi/EOSCnode)
- [SURF EOSC Service Catalogue Demonstrator](https://gitlab.com/rsc-surf-nl/eosc-tools/eosc-services-catalog)
