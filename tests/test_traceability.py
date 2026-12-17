"""Traceability checks between the legacy analysis, the SharePoint design and the test matrix."""

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ANALYSIS = json.loads((ROOT / "docs" / "legacy-analysis.json").read_text())
WORKFLOW = json.loads((ROOT / "docs" / "legacy-workflow-analysis.json").read_text())
LISTS = json.loads((ROOT / "sharepoint" / "lists.json").read_text())["lists"]
UAT = list(csv.DictReader((ROOT / "testing" / "uat-matrix.csv").open(encoding="utf-8")))
FIELD_TYPES = {"Text", "Note", "Number", "Boolean", "DateTime", "Choice", "User", "URL"}
XSD_TO_SP = {
    "requiredString": {"Text", "Note", "Choice"},
    "string": {"Text", "Note", "User", "Choice"},
    "date": {"DateTime"},
    "boolean": {"Boolean"},
    "double": {"Number"},
}


def requests_list():
    return next(lst for lst in LISTS if lst["title"] == "Leave Requests")


def test_every_infopath_field_has_a_column_of_a_compatible_type():
    by_source = {c["source"]: c for c in requests_list()["columns"] if c["source"]}
    for field in ANALYSIS["fields"]:
        assert field["name"] in by_source, (
            f"no column for InfoPath field {field['name']}"
        )
        assert by_source[field["name"]]["type"] in XSD_TO_SP[field["xsd_type"]], field[
            "name"
        ]


def test_required_infopath_fields_stay_required():
    by_source = {c["source"]: c for c in requests_list()["columns"] if c["source"]}
    for field in ANALYSIS["fields"]:
        if field["required"]:
            assert by_source[field["name"]]["required"], field["name"]


def test_list_schema_is_well_formed():
    for lst in LISTS:
        names = [c["internalName"] for c in lst["columns"]]
        assert len(names) == len(set(names)), lst["title"]
        assert names[0] == "Title"
        for c in lst["columns"]:
            assert c["type"] in FIELD_TYPES, c
            assert c["internalName"].isidentifier() and " " not in c["internalName"]
            if c["type"] == "Choice":
                assert (
                    c["choices"] and c.get("default", c["choices"][0]) in c["choices"]
                )


def test_leave_type_choices_match_the_lookup_seed():
    choices = next(
        c for c in requests_list()["columns"] if c["internalName"] == "LeaveType"
    )["choices"]
    seed = next(lst for lst in LISTS if lst["title"] == "Leave Types")["seed"]
    assert choices == seed


def test_every_rule_from_the_analysis_has_a_test_case():
    covered = {row["covers"] for row in UAT}
    for f in ANALYSIS["findings"]:
        if f["pattern"] == "validation":
            field = f["location"].split(" - ")[0]
            assert f"validation:{field}" in covered, field
        if f["pattern"] == "formatting_hide":
            assert f"formatting_hide:{f['location'].split(' / ')[-1]}" in covered


def test_redesigned_and_branching_workflow_steps_are_tested():
    covered = {row["covers"] for row in UAT}
    for f in WORKFLOW["findings"]:
        if f["disposition"] == "redesign" or f["pattern"] == "IfElseActivity":
            assert f["pattern"] in covered, f["pattern"]


def test_uat_ids_are_unique_and_results_are_recorded_honestly():
    ids = [row["id"] for row in UAT]
    assert len(ids) == len(set(ids))
    for row in UAT:
        assert row["legacy_result"] in {"Not run", "Pass", "Fail", "N/A"}
        assert row["modern_result"] in {"Not run", "Pass", "Fail", "N/A"}
