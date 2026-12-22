from __future__ import annotations

from pathlib import Path

import pytest

from arelle.api.Session import Session
from arelle.RuntimeOptions import RuntimeOptions

_TAXONOMY = """<?xml version="1.0" encoding="UTF-8"?>
<xs:schema xmlns:xs="http://www.w3.org/2001/XMLSchema"
           xmlns:xbrli="http://www.xbrl.org/2003/instance"
           xmlns:xbrldt="http://xbrl.org/2005/xbrldt"
           xmlns:link="http://www.xbrl.org/2003/linkbase"
           xmlns:xlink="http://www.w3.org/1999/xlink"
           targetNamespace="http://example.com/eg"
           elementFormDefault="qualified">
  <xs:annotation>
    <xs:appinfo>
      <link:linkbaseRef xlink:type="simple" xlink:href="formula.xml"
                        xlink:arcrole="http://www.w3.org/1999/xlink/properties/linkbase"/>
    </xs:appinfo>
  </xs:annotation>
  <xs:import namespace="http://www.xbrl.org/2003/instance"
             schemaLocation="http://www.xbrl.org/2003/xbrl-instance-2003-12-31.xsd"/>
  <xs:import namespace="http://xbrl.org/2005/xbrldt" schemaLocation="http://www.xbrl.org/2005/xbrldt-2005.xsd"/>
  <xs:element name="Amount" id="eg_Amount" type="xbrli:monetaryItemType"
              substitutionGroup="xbrli:item" xbrli:periodType="instant"/>
  <xs:element name="Out" id="eg_Out" type="xbrli:monetaryItemType"
              substitutionGroup="xbrli:item" xbrli:periodType="instant"/>
  <xs:element name="D" id="eg_D" type="xbrli:stringItemType" substitutionGroup="xbrldt:dimensionItem"
              abstract="true" xbrli:periodType="instant"/>
  <xs:element name="R" id="eg_R" type="xbrli:stringItemType" substitutionGroup="xbrldt:dimensionItem"
              abstract="true" xbrli:periodType="instant"/>
  <xs:element name="X" id="eg_X" type="xbrli:stringItemType" substitutionGroup="xbrldt:dimensionItem"
              abstract="true" xbrli:periodType="instant"/>
  <xs:element name="m1" id="eg_m1" type="xbrli:stringItemType" substitutionGroup="xbrli:item"
              abstract="true" xbrli:periodType="instant"/>
  <xs:element name="m2" id="eg_m2" type="xbrli:stringItemType" substitutionGroup="xbrli:item"
              abstract="true" xbrli:periodType="instant"/>
  <xs:element name="m3" id="eg_m3" type="xbrli:stringItemType" substitutionGroup="xbrli:item"
              abstract="true" xbrli:periodType="instant"/>
  <xs:element name="r1" id="eg_r1" type="xbrli:stringItemType" substitutionGroup="xbrli:item"
              abstract="true" xbrli:periodType="instant"/>
  <xs:element name="r2" id="eg_r2" type="xbrli:stringItemType" substitutionGroup="xbrli:item"
              abstract="true" xbrli:periodType="instant"/>
  <xs:element name="x1" id="eg_x1" type="xbrli:stringItemType" substitutionGroup="xbrli:item"
              abstract="true" xbrli:periodType="instant"/>
</xs:schema>
"""


def _coveringFilter(name: str, dimension: str, member: str) -> str:
    return f"""
    <df:explicitDimension xlink:type="resource" xlink:label="{name}.{dimension}">
      <df:dimension><df:qname>eg:{dimension}</df:qname></df:dimension>
      <df:member><df:qname>eg:{member}</df:qname></df:member>
    </df:explicitDimension>
    <variable:variableFilterArc xlink:type="arc" xlink:arcrole="http://xbrl.org/arcrole/2008/variable-filter"
                                xlink:from="{name}" xlink:to="{name}.{dimension}" complement="false" cover="true"/>"""


# A fact variable that covers only the concept and the dimensions in members.
def _variable(name: str, members: dict[str, str]) -> str:
    filters = "".join(_coveringFilter(name, dimension, member) for dimension, member in members.items())
    return f"""
    <variable:factVariable xlink:type="resource" xlink:label="{name}" bindAsSequence="false" fallbackValue="0"/>
    <variable:variableArc xlink:type="arc" xlink:arcrole="http://xbrl.org/arcrole/2008/variable-set"
                          xlink:from="f" xlink:to="{name}" name="{name}"/>
    <cf:conceptName xlink:type="resource" xlink:label="{name}.concept">
      <cf:concept><cf:qname>eg:Amount</cf:qname></cf:concept>
    </cf:conceptName>
    <variable:variableFilterArc xlink:type="arc" xlink:arcrole="http://xbrl.org/arcrole/2008/variable-filter"
                                xlink:from="{name}" xlink:to="{name}.concept" complement="false" cover="true"/>
    {filters}"""


# Formula f, the sum of the variables.
def _formula(variables: dict[str, dict[str, str]]) -> str:
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<link:linkbase xmlns:link="http://www.xbrl.org/2003/linkbase"
               xmlns:xlink="http://www.w3.org/1999/xlink"
               xmlns:generic="http://xbrl.org/2008/generic"
               xmlns:formula="http://xbrl.org/2008/formula"
               xmlns:variable="http://xbrl.org/2008/variable"
               xmlns:cf="http://xbrl.org/2008/filter/concept"
               xmlns:df="http://xbrl.org/2008/filter/dimension"
               xmlns:eg="http://example.com/eg"
               xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
               xsi:schemaLocation="http://www.xbrl.org/2003/linkbase http://www.xbrl.org/2003/xbrl-linkbase-2003-12-31.xsd
                 http://xbrl.org/2008/generic http://www.xbrl.org/2008/generic-link.xsd
                 http://xbrl.org/2008/formula http://www.xbrl.org/2008/formula.xsd
                 http://xbrl.org/2008/variable http://www.xbrl.org/2008/variable.xsd
                 http://xbrl.org/2008/filter/concept http://www.xbrl.org/2008/concept-filter.xsd
                 http://xbrl.org/2008/filter/dimension http://www.xbrl.org/2008/dimension-filter.xsd">
  <link:roleRef roleURI="http://www.xbrl.org/2008/role/link"
                xlink:type="simple" xlink:href="http://www.xbrl.org/2008/generic-link.xsd#standard-link-role"/>
  <link:arcroleRef arcroleURI="http://xbrl.org/arcrole/2008/variable-set"
                   xlink:type="simple" xlink:href="http://www.xbrl.org/2008/variable.xsd#variable-set"/>
  <link:arcroleRef arcroleURI="http://xbrl.org/arcrole/2008/variable-filter"
                   xlink:type="simple" xlink:href="http://www.xbrl.org/2008/variable.xsd#variable-filter"/>
  <generic:link xlink:type="extended" xlink:role="http://www.xbrl.org/2008/role/link">
    <formula:formula xlink:type="resource" xlink:label="f" id="f" value="{' + '.join(f'${name}' for name in variables)}"
                     source="formula:uncovered" aspectModel="dimensional" implicitFiltering="true">
      <formula:decimals>0</formula:decimals>
      <formula:aspects><formula:concept><formula:qname>eg:Out</formula:qname></formula:concept></formula:aspects>
    </formula:formula>
    {"".join(_variable(name, members) for name, members in variables.items())}
  </generic:link>
</link:linkbase>
"""


def _context(id: str, members: dict[str, str]) -> str:
    segment = "".join(
        f'<xbrldi:explicitMember dimension="eg:{dimension}">eg:{member}</xbrldi:explicitMember>'
        for dimension, member in members.items()
    )
    return f"""
  <xbrli:context id="{id}">
    <xbrli:entity>
      <xbrli:identifier scheme="http://example.com/entity">E</xbrli:identifier>
      <xbrli:segment>{segment}</xbrli:segment>
    </xbrli:entity>
    <xbrli:period><xbrli:instant>2026-12-31</xbrli:instant></xbrli:period>
  </xbrli:context>"""


# One eg:Amount fact for each value, with the given dimensions.
def _instance(facts: dict[int, dict[str, str]]) -> str:
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<xbrli:xbrl xmlns:xbrli="http://www.xbrl.org/2003/instance"
            xmlns:link="http://www.xbrl.org/2003/linkbase"
            xmlns:xlink="http://www.w3.org/1999/xlink"
            xmlns:xbrldi="http://xbrl.org/2006/xbrldi"
            xmlns:iso4217="http://www.xbrl.org/2003/iso4217"
            xmlns:eg="http://example.com/eg">
  <link:schemaRef xlink:type="simple" xlink:href="taxonomy.xsd"/>
  {"".join(_context(f"c{value}", members) for value, members in facts.items())}
  <xbrli:unit id="EUR"><xbrli:measure>iso4217:EUR</xbrli:measure></xbrli:unit>
  {"".join(f'<eg:Amount contextRef="c{value}" unitRef="EUR" decimals="0">{value}</eg:Amount>' for value in facts)}
</xbrli:xbrl>
"""


def _formulaLogs(
    tmp_path: Path, variables: dict[str, dict[str, str]], facts: dict[int, dict[str, str]], winnowing: bool
) -> str:
    (tmp_path / "taxonomy.xsd").write_text(_TAXONOMY, encoding="utf-8")
    (tmp_path / "formula.xml").write_text(_formula(variables), encoding="utf-8")
    (tmp_path / "instance.xml").write_text(_instance(facts), encoding="utf-8")
    with Session() as session:
        session.run(
            RuntimeOptions(
                entrypointFile=str(tmp_path / "instance.xml"),
                workOffline=True,
                logFile="logToBuffer",
                logFormat="[%(messageCode)s] %(message)s",
                validate=True,
                formulaAction="run",
                formulaVarSetExprResult=True,
                formulaVarFilterWinnowing=winnowing,
            )
        )
        return session.get_logs("text")


@pytest.mark.parametrize("winnowing", [False, True], ids=["bulk", "traced"])
def test_aspect_no_preceding_variable_reports_matches_facts_without_it(tmp_path: Path, winnowing: bool) -> None:
    logs = _formulaLogs(
        tmp_path,
        {"a": {"D": "m1"}, "b": {"D": "m2"}},
        {100: {"D": "m1", "R": "r1"}, 5: {"D": "m2", "R": "r1"}, 3: {"D": "m2", "R": "r2", "X": "x1"}},
        winnowing,
    )
    assert "Evaluated: 100 + 5" in logs
    assert "Evaluated: [[0]] + 3" in logs
    assert "Variable set f evaluations: 2 x 2" in logs
    if winnowing:
        assert "Fact Variable b implicit filter eg:X passes 1 facts" in logs


# $a covers X, but $b doesn't and its fact lacks X, so $c must not bind to the fact with X.
@pytest.mark.parametrize("winnowing", [False, True], ids=["bulk", "traced"])
def test_aspect_covered_by_one_preceding_variable_still_matches_another(tmp_path: Path, winnowing: bool) -> None:
    logs = _formulaLogs(
        tmp_path,
        {"a": {"D": "m1", "X": "x1"}, "b": {"D": "m2"}, "c": {"D": "m3"}},
        {100: {"D": "m1", "X": "x1"}, 10: {"D": "m2"}, 1: {"D": "m3"}, 2: {"D": "m3", "X": "x1"}},
        winnowing,
    )
    assert "Evaluated: 100 + 10 + 1" in logs
    assert "Evaluated: 100 + 10 + 2" not in logs
