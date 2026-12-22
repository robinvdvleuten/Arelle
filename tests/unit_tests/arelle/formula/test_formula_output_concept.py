from __future__ import annotations

from pathlib import Path

from arelle.api.Session import Session
from arelle.RuntimeOptions import RuntimeOptions

_TAXONOMY = """<?xml version="1.0" encoding="UTF-8"?>
<xs:schema xmlns:xs="http://www.w3.org/2001/XMLSchema"
           xmlns:xbrli="http://www.xbrl.org/2003/instance"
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
  <xs:element name="Amount" id="eg_Amount" type="xbrli:monetaryItemType"
              substitutionGroup="xbrli:item" xbrli:periodType="instant"/>
  <xs:element name="Out" id="eg_Out" type="xbrli:monetaryItemType"
              substitutionGroup="xbrli:item" xbrli:periodType="instant"/>
</xs:schema>
"""


def _variableSet(resource: str, label: str) -> str:
    return f"""
    {resource}
    <variable:factVariable xlink:type="resource" xlink:label="{label}.v" bindAsSequence="false"/>
    <variable:variableArc xlink:type="arc" xlink:arcrole="http://xbrl.org/arcrole/2008/variable-set"
                          xlink:from="{label}" xlink:to="{label}.v" name="v"/>
    <cf:conceptName xlink:type="resource" xlink:label="{label}.c">
      <cf:concept><cf:qname>eg:Amount</cf:qname></cf:concept>
    </cf:conceptName>
    <variable:variableFilterArc xlink:type="arc" xlink:arcrole="http://xbrl.org/arcrole/2008/variable-filter"
                                xlink:from="{label}.v" xlink:to="{label}.c" complement="false" cover="true"/>"""


def _formula(label: str, concept: str) -> str:
    return _variableSet(
        f"""<formula:formula xlink:type="resource" xlink:label="{label}" id="{label}" value="$v"
                     source="formula:uncovered" aspectModel="dimensional" implicitFiltering="true">
      <formula:decimals>0</formula:decimals>
      <formula:aspects><formula:concept><formula:qname>{concept}</formula:qname></formula:concept></formula:aspects>
    </formula:formula>""",
        label,
    )


# Formula f names a concept outside the DTS; formula g and assertion a must still run.
_FORMULA = f"""<?xml version="1.0" encoding="UTF-8"?>
<link:linkbase xmlns:link="http://www.xbrl.org/2003/linkbase"
               xmlns:xlink="http://www.w3.org/1999/xlink"
               xmlns:generic="http://xbrl.org/2008/generic"
               xmlns:formula="http://xbrl.org/2008/formula"
               xmlns:va="http://xbrl.org/2008/assertion/value"
               xmlns:variable="http://xbrl.org/2008/variable"
               xmlns:cf="http://xbrl.org/2008/filter/concept"
               xmlns:eg="http://example.com/eg"
               xmlns:ext="http://example.com/ext"
               xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
               xsi:schemaLocation="http://www.xbrl.org/2003/linkbase http://www.xbrl.org/2003/xbrl-linkbase-2003-12-31.xsd
                 http://xbrl.org/2008/generic http://www.xbrl.org/2008/generic-link.xsd
                 http://xbrl.org/2008/formula http://www.xbrl.org/2008/formula.xsd
                 http://xbrl.org/2008/assertion/value http://www.xbrl.org/2008/value-assertion.xsd
                 http://xbrl.org/2008/variable http://www.xbrl.org/2008/variable.xsd
                 http://xbrl.org/2008/filter/concept http://www.xbrl.org/2008/concept-filter.xsd">
  <link:roleRef roleURI="http://www.xbrl.org/2008/role/link"
                xlink:type="simple" xlink:href="http://www.xbrl.org/2008/generic-link.xsd#standard-link-role"/>
  <link:arcroleRef arcroleURI="http://xbrl.org/arcrole/2008/variable-set"
                   xlink:type="simple" xlink:href="http://www.xbrl.org/2008/variable.xsd#variable-set"/>
  <link:arcroleRef arcroleURI="http://xbrl.org/arcrole/2008/variable-filter"
                   xlink:type="simple" xlink:href="http://www.xbrl.org/2008/variable.xsd#variable-filter"/>
  <generic:link xlink:type="extended" xlink:role="http://www.xbrl.org/2008/role/link">
    {_formula("f", "ext:NotInDts")}
    {_formula("g", "eg:Out")}
    {_variableSet('''<va:valueAssertion xlink:type="resource" xlink:label="a" id="a" test="$v gt 100"
                       aspectModel="dimensional" implicitFiltering="true"/>''', "a")}
  </generic:link>
</link:linkbase>
"""

_INSTANCE = """<?xml version="1.0" encoding="UTF-8"?>
<xbrli:xbrl xmlns:xbrli="http://www.xbrl.org/2003/instance"
            xmlns:link="http://www.xbrl.org/2003/linkbase"
            xmlns:xlink="http://www.w3.org/1999/xlink"
            xmlns:iso4217="http://www.xbrl.org/2003/iso4217"
            xmlns:eg="http://example.com/eg">
  <link:schemaRef xlink:type="simple" xlink:href="taxonomy.xsd"/>
  <xbrli:context id="c0">
    <xbrli:entity><xbrli:identifier scheme="http://example.com/entity">E</xbrli:identifier></xbrli:entity>
    <xbrli:period><xbrli:instant>2026-12-31</xbrli:instant></xbrli:period>
  </xbrli:context>
  <xbrli:unit id="EUR"><xbrli:measure>iso4217:EUR</xbrli:measure></xbrli:unit>
  <eg:Amount contextRef="c0" unitRef="EUR" decimals="0">10</eg:Amount>
</xbrli:xbrl>
"""


def test_output_concept_outside_dts_fails_only_its_formula(tmp_path: Path) -> None:
    (tmp_path / "taxonomy.xsd").write_text(_TAXONOMY, encoding="utf-8")
    (tmp_path / "formula.xml").write_text(_FORMULA, encoding="utf-8")
    (tmp_path / "instance.xml").write_text(_INSTANCE, encoding="utf-8")
    with Session() as session:
        session.run(
            RuntimeOptions(
                entrypointFile=str(tmp_path / "instance.xml"),
                workOffline=True,
                logFile="logToBuffer",
                logFormat="[%(messageCode)s] %(message)s",
                validate=True,
                keepOpen=True,
                formulaAction="run",
                formulaAsserResultCounts=True,
            )
        )
        logs = session.get_logs("text")
        output = session.get_models()[0].formulaOutputInstance
        assert output is not None
        outputFacts = [(str(fact.qname), fact.value) for fact in output.facts]
    assert "[xbrlfe:missingConceptRule] Formula f concept ext:NotInDts" in logs
    assert outputFacts == [("eg:Out", "10")]
    assert "Value Assertion a evaluations : 0 satisfied, 1 not satisfied" in logs
