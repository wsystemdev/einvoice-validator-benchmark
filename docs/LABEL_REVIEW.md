# How the expected results were set, and what changed after the first run

**Expected results are decided before looking at any tool's verdict** and written into `corpus/manifest.json`:

- Official files (KoSIT test suite, CEN examples, Mustang tests) are labelled by their upstream source: positive test instances are valid. The two negative Mustang XML files are labelled from Mustang's own test assertions.
- Synthetic invalid files break exactly one rule on purpose (a few break three or four). The expected rule id comes from reading the rule text in the pinned Schematron, not from a tool run. `tools/build_corpus.py` refuses to build if an expected rule id is missing from the pinned rule artefacts.
- A mutation that also breaks the XML Schema in one syntax (for example a missing mandatory element in UBL) is labelled `XSD` for that syntax, found automatically with the official XSDs. The original rule ids are tolerated as extras there.
- Rule ids that legitimately fire together with the expected one (for example BR-CO-13 when the sum of lines is wrong) are listed per file in `tolerated_extra`, so they are not counted as extra.

After a first run of the three local tools, every file where a tool disagreed with its label was read against the rule text or the official configuration. The labels below were **corrected because the label was wrong, not because tools disagreed**. Where the label was right and a tool deviated, the label stayed and the deviation is counted against the tool (see `results/*/REPORT.md`, section "Where each tool fails").

| Change | Why |
|---|---|
| Removed the BR-CO-25 mutation (due date or payment terms required) | The rule id does not exist in the pinned CEN artefacts (EN 16931 validation 1.3.x as bundled in the KoSIT configuration 2026-08-31), so no tool could report it. |
| BR-DE-17 (invoice type code outside the XRechnung list) moved from "invalid" to "valid, warning BR-DE-17 expected" | The XRechnung Schematron words it as SHOULD; every tool reports it as a warning. |
| BR-CL-23 (unit code outside UN/ECE Rec 20/21) split in two: generic EN 16931 = invalid; XRechnung = valid with warning | The official `scenarios.xml` of the KoSIT XRechnung configuration sets `customLevel warning` for BR-CL-23 in every XRechnung scenario, but not in the generic EN 16931 scenarios. |
| MULTI-2 uses BR-CO-16 instead of BR-CO-25; BR-11 tolerated | Follows from the two changes above; omitting the whole buyer address also removes the country code (BR-11). |
| Dropped Mustang's `validXRechnung.pdf` and `invalidXRechnung.pdf` | They embed XRechnung 1.2 (`urn:xoev-de:kosit:standard:xrechnung_1.2`); XRechnung 3.0 tools rightly do not accept that identifier, so the label would not be meaningful. |
| CEN examples: excluded 7 of 34 | 3 are ZUGFeRD 1.0 documents (`urn:ferd:CrossIndustryDocument:invoice:1p0`) and 4 are Peppol BIS Billing 3 files. None of the compared tools bundles the OpenPeppol rules, and ZUGFeRD 1.0 is not EN 16931. |

## Disagreements with labels that were kept

These are real differences between tools and the official reference; they are visible in the report.

- **W System image and Mustang reject the two official XRechnung CVD samples** that KoSIT accepts (`BR-CL-13`; the KoSIT CVD scenario downgrades it). The W System engine applies the severity overrides of the KoSIT *Extension* scenario only, not those of the standard and CVD scenarios.
- **W System image and Mustang reject XRechnung invoices with a non-listed unit code** (`BR-CL-23`) that KoSIT accepts with a warning, for the same reason.
- **Mustang does not know the XRechnung Extension scenario** and rejects some official Extension samples; it also reports Factur-X Schematron ids (`FX-SCH-A-…`) instead of the CEN ids for several code-list rules on CII, so its "expected rule id found" figure undercounts what it detects.
- **Mustang fails with an internal exception** (`ReferencedDocument.getTypeCode() is null`) on two official CEN CII examples.
