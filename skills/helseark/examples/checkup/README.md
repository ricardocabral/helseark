# Invented multi-domain checkup

This example follows one person through a packet of lab results, imaging, stress
testing, spirometry, body composition, a questionnaire, reported family history
and a recommendation communicated by a clinician. A historical blood result
keeps its own date and resource.

- [Profile](profile.fhir.json)
- [Retained text source](sources/checkup.txt), [captioned still](sources/renal-still.png) and [unlabeled frame](sources/unlabelled-frame.png)
- [Draft collection Bundle](drafts/combined/bundle.fhir.json)
- [Readable evidence](drafts/combined/evidence.md), [import inventory](drafts/combined/import.json) and [review note](drafts/combined/review.md)

Every name, fact and image is invented. Human review is pending. The attachment
paths resolve from `drafts/combined/` and would also resolve unchanged from a
future `records/combined/` after an actual approval. For the modeling choices,
see [practical FHIR R4 modeling](../../references/modeling.md).

To check the supplied draft, run the [portable validator](../../references/portable-files.md)
from the skill folder.

```sh
python3 scripts/validate.py examples/checkup/drafts/combined \
  --person 55555555-5555-4555-8555-555555555555
```
