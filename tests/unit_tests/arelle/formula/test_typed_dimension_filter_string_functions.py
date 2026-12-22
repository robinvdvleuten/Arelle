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
  <xs:element name="Row" id="eg_Row" type="xs:string"/>
  <xs:element name="T1" id="eg_T1" type="xbrli:stringItemType" substitutionGroup="xbrldt:dimensionItem"
              abstract="true" xbrli:periodType="instant" xbrldt:typedDomainRef="#eg_Row"/>
</xs:schema>
"""

# $v selects eg:Amount with a typed dimension filter on eg:T1 whose @test is {test}.
_FORMULA = """<?xml version="1.0" encoding="UTF-8"?>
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
    <formula:formula xlink:type="resource" xlink:label="f" id="f" value="$v"
                     source="formula:uncovered" aspectModel="dimensional" implicitFiltering="true">
      <formula:decimals>0</formula:decimals>
      <formula:aspects><formula:concept><formula:qname>eg:Out</formula:qname></formula:concept></formula:aspects>
    </formula:formula>
    <variable:factVariable xlink:type="resource" xlink:label="v" bindAsSequence="false"/>
    <variable:variableArc xlink:type="arc" xlink:arcrole="http://xbrl.org/arcrole/2008/variable-set"
                          xlink:from="f" xlink:to="v" name="v"/>
    <cf:conceptName xlink:type="resource" xlink:label="concept">
      <cf:concept><cf:qname>eg:Amount</cf:qname></cf:concept>
    </cf:conceptName>
    <variable:variableFilterArc xlink:type="arc" xlink:arcrole="http://xbrl.org/arcrole/2008/variable-filter"
                                xlink:from="v" xlink:to="concept" complement="false" cover="true"/>
    <df:typedDimension xlink:type="resource" xlink:label="row" test="{test}">
      <df:dimension><df:qname>eg:T1</df:qname></df:dimension>
    </df:typedDimension>
    <variable:variableFilterArc xlink:type="arc" xlink:arcrole="http://xbrl.org/arcrole/2008/variable-filter"
                                xlink:from="v" xlink:to="row" complement="false" cover="true"/>
  </generic:link>
</link:linkbase>
"""

_INSTANCE = """<?xml version="1.0" encoding="UTF-8"?>
<xbrli:xbrl xmlns:xbrli="http://www.xbrl.org/2003/instance"
            xmlns:link="http://www.xbrl.org/2003/linkbase"
            xmlns:xlink="http://www.w3.org/1999/xlink"
            xmlns:xbrldi="http://xbrl.org/2006/xbrldi"
            xmlns:iso4217="http://www.xbrl.org/2003/iso4217"
            xmlns:eg="http://example.com/eg">
  <link:schemaRef xlink:type="simple" xlink:href="taxonomy.xsd"/>
  <xbrli:context id="a">
    <xbrli:entity>
      <xbrli:identifier scheme="http://example.com/entity">E</xbrli:identifier>
      <xbrli:segment><xbrldi:typedMember dimension="eg:T1"><eg:Row>a</eg:Row></xbrldi:typedMember></xbrli:segment>
    </xbrli:entity>
    <xbrli:period><xbrli:instant>2026-12-31</xbrli:instant></xbrli:period>
  </xbrli:context>
  <xbrli:context id="b">
    <xbrli:entity>
      <xbrli:identifier scheme="http://example.com/entity">E</xbrli:identifier>
      <xbrli:segment><xbrldi:typedMember dimension="eg:T1"><eg:Row>b</eg:Row></xbrldi:typedMember></xbrli:segment>
    </xbrli:entity>
    <xbrli:period><xbrli:instant>2026-12-31</xbrli:instant></xbrli:period>
  </xbrli:context>
  <xbrli:unit id="EUR"><xbrli:measure>iso4217:EUR</xbrli:measure></xbrli:unit>
  <eg:Amount contextRef="a" unitRef="EUR" decimals="0">10</eg:Amount>
  <eg:Amount contextRef="b" unitRef="EUR" decimals="0">20</eg:Amount>
</xbrli:xbrl>
"""


def _formulaLogs(tmp_path: Path, test: str) -> str:
    (tmp_path / "taxonomy.xsd").write_text(_TAXONOMY, encoding="utf-8")
    (tmp_path / "formula.xml").write_text(_FORMULA.replace("{test}", test), encoding="utf-8")
    (tmp_path / "instance.xml").write_text(_INSTANCE, encoding="utf-8")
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
            )
        )
        return session.get_logs("text")


# The context item of the filter test is the xbrldi:typedMember element, which has element-only content.
@pytest.mark.parametrize("test", [
    "normalize-space(.) = 'a'",
    "contains(., 'a')",
    "starts-with(., 'a')",
    "string-length(.) = 1",
])
def test_string_function_on_typed_member_raises_FOTY0012(tmp_path: Path, test: str) -> None:
    logs = _formulaLogs(tmp_path, test.replace("'", "&apos;"))
    assert "[err:FOTY0012]" in logs
    assert "Evaluated" not in logs


# fn:string, and an omitted argument that defaults to it, use the string value, which every node has.
@pytest.mark.parametrize("test", [
    "string(.) = 'a'",
    "normalize-space() = 'a'",
    "string-length() = 1 and string() = 'a'",
])
def test_string_value_of_typed_member_selects_fact(tmp_path: Path, test: str) -> None:
    logs = _formulaLogs(tmp_path, test.replace("'", "&apos;"))
    assert "err:" not in logs
    assert "Evaluated: 10" in logs
    assert "Evaluated: 20" not in logs
