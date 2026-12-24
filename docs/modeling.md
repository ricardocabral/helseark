# Practical FHIR R4 modeling

Start with the selected person's confirmed profile and the retained source.
Draft a FHIR R4 `Bundle` of type `collection`, cite each clinical fact, and
record uncertainty for human review. Use one local UUID `fullUrl` per resource
and use that exact URN for references within the Bundle. Keep source attachment
paths valid at both the draft and accepted directory depth. The invented checkup
includes the source, draft Bundle, evidence and review note. [Checkup example](../examples/checkup/README.md)

## Measurements and laboratory reports

- **Absolute and relative counts.** Give absolute and percentage differential
  results distinct `Observation` resources with their own source labels and
  `valueQuantity` values and units. A `DiagnosticReport.result` can link both.
  Keep a historical repeat in a separate Observation at the source's date
  precision. A historical repeat is a different measurement from a correction
  to the same result.
- **Timed collection.** For a 24-hour urine specimen, record the known collection
  period, stated duration and total collected volume in
  `Specimen.collection.collectedPeriod`, `duration` and `quantity`. Link result
  Observations through `specimen`. Preserve a reported bound in
  `valueQuantity.comparator` and keep its units, such as mass per 24 hours.
- **Conditional ranges.** Keep separate `referenceRange` entries for distinct
  source conditions, with `appliesTo`, `age` or `text` as appropriate. Preserve
  the source wording in `text` when qualifiers or thresholds cannot be represented
  faithfully as simple bounds. If applicability is unknown, retain the alternatives
  and record that uncertainty for review. Preserve the source's interpretation
  if supplied.
- **Serology.** A reported numeric index fits `valueQuantity`. If the laboratory
  supplies a qualitative interpretation of that same number, retain it in
  `interpretation`. Use a separate coded or textual value for a separately
  reported qualitative result. Cite each field and leave threshold calculations
  to the source.
- **Derived results.** Keep the reported result and method. Use `derivedFrom`
  links when the source names the input observations and those exact inputs are
  available in the Bundle. A lipid report can supply the calculated non-HDL
  value directly. Leave unsupported calculations unresolved.
- **Urine sediment.** A reported count interval such as “2–4 /HPF” fits
  `valueRange`, while a reported category such as “rare” can use
  `valueCodeableConcept.text`. Keep the interval and its unit as reported.

## Imaging and functional tests

- **Imaging.** Keep the report and its conclusion in `DiagnosticReport`, with
  measurements linked through `result`. Laterality can be part of each
  measurement's `Observation.bodySite.text` when stated. A captioned still can
  use a `Media` resource linked through `DiagnosticReport.media`, with a local
  attachment. Preserve unstructured or unsupported images in a
  `DocumentReference` and explain their coverage in the review note. Use
  `ImagingStudy` when the source supplies structured study information.
- **Stress testing.** Use separate Observations for peak effort and for each
  reported recovery time. A recovery Observation can hold the relative offset
  and related measurements as components. Preserve the exam date and the
  reference point for elapsed time. Populate clock times only when the source
  supplies them at the precision required by FHIR.
- **Spirometry and body composition.** Components can group measurements from
  one assessment with shared timing and context. Keep FEV1, FVC, FEV1/FVC and
  percent predicted distinct, and retain the source's phase or method. For body
  composition, preserve the source's method and each quantity's unit. Use
  separate result Observations when timing, specimen, status or provenance
  differs between measurements.

## Reported history and recommendations

Keep questionnaire answers as `QuestionnaireResponse.item.answer` and attribute
the source when it is known. Use `FamilyMemberHistory` for a reported relative's
condition, with the person's record as `patient` and the relative's relationship
explicit. Preserve who reported it. For a recommendation communicated in a
source, a `Communication` can retain the wording in `payload` and the speaker
in `sender`. Create an order or plan only when the source supplies one.

Leave source labels and unit spelling intact. Terminology enrichment requires
source context, offline evidence and human review. Source statuses such as
`final` and `completed` describe the original clinical record or event. Human
approval applies to the exact draft files and is recorded separately.
[Terminology guide](terminology.md) · [Review a draft](how-to.md#review-a-draft)
