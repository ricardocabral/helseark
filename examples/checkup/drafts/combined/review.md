# Review required

This invented draft is for Morgan Example, local ID
`55555555-5555-4555-8555-555555555555`. The packet explicitly names and
identifies the person. A real import requires a human to confirm the profile
and source assignment, then approve the exact final files.

The 39-line text source is readable. It contains dated current results and one
historical result with month precision. The captioned still is linked as media
using the source's label. The unlabeled frame is retained as an attachment.
No view, scale or clinical finding can be transcribed from that frame. Both
images are synthetic illustrations. All imaging findings come from the text.

Before approval, compare the [citations](evidence.md) with the source and
[Bundle](bundle.fhir.json). Check the 24-hour collection's period, duration and
volume separately from the albumin result, which is a bound. The renin
collection position is unavailable, so both ranges remain conditional. The
serology interpretation, non-HDL calculation, spirometry ratio and predicted
percentage come from the source. Recovery times are relative to the end of
exercise. Check which history and questionnaire facts the person reported,
and who communicated the recommendation.

The draft preserves numeric scale and partial dates. Status labels use FHIR
spelling and the questionnaire's yes/no answer uses a Boolean. Source labels
remain text because this example makes no terminology mappings.

The example tests run the offline validator on the exact draft Bundle and all
30 resources, with expected warnings for manual citations and the retained
unlabeled image. They also check the attachment paths and selected clinical
fields. The narrative citations still require field-by-field human review.
The draft has no reviewer, decision or accepted copy. Any change requires
review of the new bytes.
