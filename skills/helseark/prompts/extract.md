# Extract a draft

Follow the [shared rules](../instructions.md). Ask only for missing inputs.
Confirm the source's identity separately and retain the source unchanged.

Create a new FHIR collection Bundle with the confirmed Patient, a
DocumentReference pointing to the local source and explicit subject references.
Use unique resource UUIDs and matching `urn:uuid:<id>` references. Keep source
paths valid in both the draft and accepted locations. Follow the
[modeling guide](../references/modeling.md).

Inspect the original page by page. Distinguish current results from historical
comparisons, independent measurements from components and reference intervals
from reported values. Attribute personal notes. If a page is unreadable, ask for
a separate readable export or labeled transcription and record the gap.

Return `bundle.fhir.json`, `evidence.md` and `review.md`, along with any import
manifest, authorized page text, machine evidence and mapping proposals. If
using the [file tools](../references/portable-files.md), replace the scaffold
notes and complete page coverage before checking. Report the actual paths,
checks and limitations. Show the final files for explicit human review.
