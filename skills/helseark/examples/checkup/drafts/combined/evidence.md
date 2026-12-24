# Evidence for the invented checkup draft

The line numbers refer to [checkup.txt](../../sources/checkup.txt). Each target
number is the last three digits of a resource's ID in [the Bundle](bundle.fhir.json).
For example, 004 is `Observation/55555555-5555-4555-8555-000000000004`. The
Patient is identified separately below.

## Identity and shared fields

| Target | Line | Exact quote and use |
| --- | --- | --- |
| Patient `/id`, `/identifier/0/value` | 3 | `55555555-5555-4555-8555-555555555555` |
| Patient `/name/0/text` | 2 | `Morgan Example` |
| All `/subject/reference` and 027 `/patient/reference` | 2–3 | `Person: Morgan Example` and `Local person ID: 55555555-5555-4555-8555-555555555555` apply to this packet. |
| 001 `/description` | 1 | `Invented checkup packet SYNTH-CHECKUP-01` |
| 004–005, 007–013, 015 `/status`, `/effectiveDateTime`; 006 `/status`; 015 `/code/text` | 6 | `Checkup laboratory report \| Final \| Current result date 2026-04-18`. The 24-hour collection supplies the effective period of 006. |
| 016–017, 019 `/status`, `/effectiveDateTime`; 019 `/code/text` | 16 | `Renal ultrasound \| Final \| Exam date 2026-04-18` |
| 020–023 `/status`, `/effectiveDateTime`; 023 `/code/text` | 22 | `Treadmill stress test \| Final \| Exam date 2026-04-18`. Relative recovery times come from lines 24–25. |
| 024 `/status`, `/effectiveDateTime` | 27 | `Spirometry \| Final \| Exam date 2026-04-18` |
| 025 `/status`, `/effectiveDateTime` | 30 | `Body composition \| Final \| Exam date 2026-04-18` |

## Laboratory results

| Target fields | Line | Exact quote and use |
| --- | --- | --- |
| 004–005 `/code/text`, `/valueQuantity` | 7 | `Neutrophils 3.40 10*3/uL; Neutrophils (%) 54.0 %`. The absolute count and percentage are distinct observations. |
| 002 `/type/text`, `/collection`; 006 `/effectivePeriod`, `/specimen` | 8 | `24-hour urine \| Collected 2026-04-17T07:00:00-03:00 to 2026-04-18T07:00:00-03:00 \| Duration 24 h \| Total volume 1650 mL` |
| 006 `/code/text`, `/valueQuantity` | 9 | `24-hour urine albumin: <3.00 mg/24 h`. The result has comparator `<` and numeric token `3.00`. |
| 003 `/type/text`; 007–008 `/specimen`, `/code/text`; 007 `/valueRange`; 008 `/valueCodeableConcept/text` | 10 | `Spot urine sediment: Erythrocytes 2–4 /HPF; Bacteria rare`. The erythrocyte interval is the measured result. |
| 009 `/code/text`, `/valueQuantity`, `/note/0/text`, `/referenceRange` | 11 | `Plasma renin activity: 1.20 ng/mL/h. Collection position not recorded. Supine 0.20–1.60 ng/mL/h; upright 0.50–4.00 ng/mL/h.` Each position belongs to its own range. |
| 010 `/code/text`, `/valueQuantity`, `/interpretation/0/text` | 12 | `Rubella IgG index 0.320 index; lab interpretation Non-reactive` |
| 011–013 `/code/text`, `/valueQuantity`; 013 `/method/text`, `/derivedFrom` | 13 | `Total cholesterol 196.00 mg/dL; HDL cholesterol 54.00 mg/dL; calculated non-HDL cholesterol (total minus HDL) 142.00 mg/dL`. The reported derivation links 013 to 011 and 012. |
| 014 `/status`, `/effectiveDateTime`, `/code/text`, `/valueQuantity` | 14 | `Historical blood differential \| Final \| 2025-10 \| Neutrophils 3.10 10*3/uL` |
| 015 `/result`, `/specimen` | 6–14 | The current laboratory section starts at `Checkup laboratory report`. Lines 7–13 give its ten results and the urine sources. Line 14 begins the separate `Historical blood differential`. |

## Imaging, stress testing and other examinations

| Target fields | Line | Exact quote and use |
| --- | --- | --- |
| 016–017 `/code/text`, `/bodySite/text`, `/valueQuantity`; 019 `/result` | 17 | `Kidney length: Right kidney 10.40 cm; Left kidney 10.10 cm` |
| 019 `/conclusion` | 18 | `No collecting system dilatation was reported.` |
| 018 `/status`, `/content/url`; 019 `/media/0`; 001 `/content/1/attachment/url` | 19 | `Still image capture completed: renal-still.png (Right kidney length view).` The label and link refer to [the supplied still](../../sources/renal-still.png). The measurements come from line 17. |
| 001 `/content/2/attachment/url` | 20 | `Second image supplied: unlabelled-frame.png (no view, scale or finding supplied).` Retain [the unlabeled frame](../../sources/unlabelled-frame.png) as source only. |
| 020 `/code/text`, `/component`; 023 `/result/0` | 23 | `Peak effort: Heart rate 158 /min; Workload 9.0 MET` |
| 021 `/code/text`, `/component`; 023 `/result/1` | 24 | `Recovery: Time since exercise ended 1 min; Heart rate 121 /min` |
| 022 `/code/text`, `/component`; 023 `/result/2` | 25 | `Recovery: Time since exercise ended 3 min; Heart rate 101 /min` |
| 024 `/code/text`, `/component` | 28 | `Baseline spirometry: FEV1 2.680 L; FVC 3.420 L; FEV1/FVC 78.4 %; FEV1 (% predicted) 95.0 %` |
| 025 `/code/text`, `/method/text`, `/component` | 31 | `Body composition by bioelectrical impedance: Body mass 72.40 kg; Body fat 24.0 %` |

## Patient-reported information and attributed recommendation

| Target fields | Line | Exact quote and use |
| --- | --- | --- |
| 026 `/status`, `/source/reference`, `/authored` | 33 | `Intake questionnaire \| Completed by Morgan Example \| 2026-04-18` |
| 026 `/item/0/text`, `/item/0/answer/0/valueBoolean` | 34 | `Question: Do you use tobacco currently? Answer: No.` The yes/no answer is represented as `false`. |
| 026 `/item/1/text`, `/item/1/answer/0/valueString` | 35 | `Question: Weekly exercise as reported? Answer: Walks to work most days.` |
| 027 `/status`, `/date`, `/relationship/text`, `/condition/0/code/text`, `/note/0` | 36 | `Family history section completed \| 2026-04-18 \| Morgan Example reports that a sibling has asthma.` The annotation author refers to the Patient as the reporter. |
| 028 `/name/0/text`; 029 `/sender/reference`, `/status`, `/sent` | 38 | `Communication completed \| 2026-04-18 \| From: Casey Example, clinician` |
| 029 `/payload/0/contentString` | 39 | `Bring the previous spirometry report to the next visit.` The sender attribution applies to the quoted recommendation. |

Resource IDs other than the source-supplied person ID, UUID URNs, questionnaire
item IDs and file URLs are local bookkeeping. The attachment media types describe
the retained bytes. The DocumentReference's `current` status describes the
reference. Source statuses use FHIR's lowercase spelling. Exact decimal tokens,
original unit labels and source date precision are carried into the draft.
