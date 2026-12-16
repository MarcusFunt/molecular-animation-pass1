"""A bounded subset of the RCSB Search text query schema.

Nested attributes in an entry result can match different entities. Query
polymer entities where appropriate and recheck entity metadata before selection.
"""

import math


ORGANISM = "rcsb_entity_source_organism.ncbi_scientific_name"
TAXONOMY = "rcsb_entity_source_organism.ncbi_taxonomy_id"
METHOD = "exptl.method"
RESOLUTION = "rcsb_entry_info.resolution_combined"
UNIPROT = ("rcsb_polymer_entity_container_identifiers."
           "reference_sequence_identifiers.database_accession")
ENTRY_ID = "rcsb_entry_container_identifiers.entry_id"
DESCRIPTION = "rcsb_polymer_entity.pdbx_description"

_TEXT = {"exact_match", "contains_phrase", "contains_words", "in"}
_NUMBER = {"equals", "greater", "less", "greater_or_equal", "less_or_equal"}
ATTRIBUTES = {ORGANISM: ("text", "entity"), TAXONOMY: ("integer", "entity"),
              METHOD: ("text", "entry"), RESOLUTION: ("number", "entry"),
              UNIPROT: ("text", "entity"), ENTRY_ID: ("text", "entry"),
              DESCRIPTION: ("text", "entity")}


def _condition(condition):
    if not isinstance(condition, dict) or set(condition) != {"attribute", "operator", "value"}:
        raise ValueError("a condition requires attribute, operator and value")
    attribute, operator, value = (condition[k] for k in ("attribute", "operator", "value"))
    if not isinstance(attribute, str) or attribute not in ATTRIBUTES:
        raise ValueError(f"unsupported RCSB attribute: {attribute}")
    kind, _ = ATTRIBUTES[attribute]
    allowed = _TEXT if kind == "text" else _NUMBER
    if not isinstance(operator, str) or operator not in allowed:
        raise ValueError(f"unsupported operator for {attribute}: {operator}")
    if kind == "text":
        values = value if operator == "in" and isinstance(value, list) else [value]
        if (operator == "in" and not isinstance(value, list)) or not values or len(values) > 100:
            raise ValueError("text 'in' requires 1–100 strings")
        if any(not isinstance(v, str) or not v.strip() or len(v) > 500 for v in values):
            raise ValueError("text values must be nonempty strings of at most 500 characters")
    elif (type(value) not in ((int,) if kind == "integer" else (int, float))
          or not math.isfinite(value)):
        raise ValueError(f"{attribute} requires a finite {kind}")
    return {"type": "terminal", "service": "text", "parameters": dict(condition)}


def validate_query(node, *, _depth=0, _count=None):
    if _count is None:
        _count = [0]
    _count[0] += 1
    if _depth > 8 or _count[0] > 100 or not isinstance(node, dict):
        raise ValueError("query must be a bounded RCSB query tree")
    if node.get("type") == "group":
        if (set(node) != {"type", "logical_operator", "nodes"}
                or node["logical_operator"] not in ("and", "or")
                or not isinstance(node["nodes"], list) or not node["nodes"]):
            raise ValueError("query groups require 'and' or 'or' and nonempty nodes")
        for child in node["nodes"]:
            validate_query(child, _depth=_depth + 1, _count=_count)
    elif node.get("type") == "terminal" and set(node) == {"type", "service", "parameters"}:
        if node["service"] == "text":
            _condition(node["parameters"])
        elif node["service"] == "full_text":
            params = node["parameters"]
            if (not isinstance(params, dict) or set(params) != {"value"}
                    or not isinstance(params["value"], str) or not params["value"].strip()
                    or len(params["value"]) > 500):
                raise ValueError("full text search requires 1–500 characters")
        else:
            raise ValueError("unsupported RCSB search service")
    else:
        raise ValueError("unsupported RCSB query node")
    return node


def compose_queries(nodes: list[dict], *, operator: str = "and") -> dict:
    if operator not in ("and", "or") or not isinstance(nodes, list) or not nodes:
        raise ValueError("composition requires nonempty nodes and 'and' or 'or'")
    query = {"type": "group", "logical_operator": operator, "nodes": nodes}
    return validate_query(query)


def build_attribute_query(conditions: list[dict], *, match: str = "and") -> dict:
    if match not in ("and", "or") or not isinstance(conditions, list) or not conditions:
        raise ValueError("attribute query requires conditions and 'and' or 'or'")
    nodes = [_condition(c) for c in conditions]
    return validate_query(nodes[0]) if len(nodes) == 1 else compose_queries(nodes, operator=match)


def matching_entities(entities: list[dict], conditions: list[dict]) -> list[str]:
    """Recheck supported entity-scoped AND conditions on each normalized entity.

    Unknown values never match. Entry-scoped predicates must be checked at
    entry level by the caller.
    """
    if not isinstance(entities, list) or not isinstance(conditions, list) or not conditions:
        raise ValueError("provide entities and nonempty entity-scoped conditions")
    for condition in conditions:
        _condition(condition)
        if ATTRIBUTES[condition["attribute"]][1] != "entity":
            raise ValueError("matching_entities accepts only entity-scoped attributes")

    def matches(actual, condition):
        values = actual if isinstance(actual, list) else [actual]
        expected, op = condition["value"], condition["operator"]
        for value in values:
            if value is None:
                continue
            if isinstance(value, str) and isinstance(expected, str):
                a, b = value.casefold(), expected.casefold()
                if (op == "exact_match" and a == b) or (op == "contains_phrase" and b in a):
                    return True
                if op == "contains_words" and set(b.split()) <= set(a.split()):
                    return True
            elif op == "in" and isinstance(value, str) and value.casefold() in {v.casefold() for v in expected}:
                return True
            elif type(value) in (int, float) and type(expected) in (int, float):
                if {"equals": value == expected, "greater": value > expected,
                    "less": value < expected, "greater_or_equal": value >= expected,
                    "less_or_equal": value <= expected}.get(op, False):
                    return True
        return False

    def attributes(entity):
        if "attributes" in entity:
            return entity["attributes"]
        organisms = entity.get("organisms") or []
        return {ORGANISM: [o.get("name") for o in organisms if isinstance(o, dict)],
                TAXONOMY: [o.get("taxonomy_id") for o in organisms if isinstance(o, dict)],
                UNIPROT: entity.get("uniprot"), DESCRIPTION: entity.get("description")}

    return [e["entity_id"] for e in entities if isinstance(e, dict) and e.get("entity_id") is not None
            and all(matches(attributes(e).get(c["attribute"]), c) for c in conditions)]


def recheck_candidate_entities(candidate_records, conditions):
    """Recheck entity-scoped AND conditions against each pinned metadata record.

    Local text matching is conservative and does not reproduce RCSB's text index.
    Entry-scoped predicates remain separate.
    """
    from .rcsb_metadata import candidate_metadata_index
    candidate_metadata_index(candidate_records)
    matching_entities([], conditions)
    return [{"accession": record["accession"], "metadata_sha256": record["record_sha256"],
             "matching_entity_ids": matching_entities(record.get("polymer_entities", []), conditions),
             "metadata_status": record.get("status"), "unavailable_fields": record.get("unavailable_fields", []),
             "scope": "entity_conditions_only"} for record in candidate_records]
