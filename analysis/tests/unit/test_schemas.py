"""Each interface schema accepts its hand-written example and rejects a broken one."""

import copy
import json
from pathlib import Path

import jsonschema
import pytest
import yaml

from fw.hdl.analysis.schemas import list_schemas, load_schema, validate

EX = Path(__file__).parent.parent / "fixtures" / "interfaces"

EXAMPLES = {
    "annotation": "fw_hdl_annotations.yaml",
    "contract": "wb_dma_de.contract.yaml",
    "dataset-record": "dataset_record.json",
    "filelist-rewrite": "fw_hdl_analysis.json",
    "kit": "axi4.kit.json",
    "report": "report.json",
    "report-records": "report_records.json",
}


def _load(name):
    text = (EX / name).read_text()
    return yaml.safe_load(text) if name.endswith(".yaml") else json.loads(text)


def test_schemas_shipped():
    assert list_schemas() == sorted(EXAMPLES)


@pytest.mark.parametrize("schema", sorted(EXAMPLES))
def test_schema_is_valid_2020_12(schema):
    jsonschema.Draft202012Validator.check_schema(load_schema(schema))


@pytest.mark.parametrize("schema,example", sorted(EXAMPLES.items()))
def test_example_validates(schema, example):
    validate(schema, _load(example))


def _break(schema, inst):
    inst = copy.deepcopy(inst)
    if schema == "annotation":
        inst["wb_dma_de"]["role"] = "maybe"
    elif schema == "contract":
        inst["boundaries"][0]["facts"][0]["by"] = "tool"  # only designers write facts
    elif schema == "filelist-rewrite":
        del inst["substitutions"][0]["generated"]
    elif schema == "kit":
        inst["channels"][0]["dir"] = "both"
    elif schema == "report":
        inst["findings"][0]["id"] = "finding zero"
    elif schema == "dataset-record":
        inst["matches"][0]["group"] = "maybe"
    else:
        inst["paths"][0]["slack_ps"] = "late"
    return inst


@pytest.mark.parametrize("schema,example", sorted(EXAMPLES.items()))
def test_broken_example_rejected(schema, example):
    with pytest.raises(jsonschema.ValidationError):
        validate(schema, _break(schema, _load(example)))
