"""English handbook copy."""

LANG = "en"
LANG_NAME = "English"
PREFIX = "/docs/"
HOME = "/en.html"
HANDBOOK = "Handbook"
DESCRIPTION = "Set up Helseark with your agent, check a draft against its source, and look up the records you approve."
START = "New to Helseark?"
START_DESCRIPTION = "Follow a fictional lab result from the original CSV to a draft you can inspect."
SKIP = "Skip to content"
MAIN_NAV = "Site navigation"
DOC_NAV = "Handbook topics"
BREADCRUMB = "Breadcrumb"
SUPPORT = "Get help"
SECURITY = "Security policy"
LICENSE = "MIT license"

SECTIONS = {
    "tutorials": ("Tutorials", "Learn by working through a fictional report."),
    "how-to": ("How-to guides", "Set up the skill, organize a report, and work with reviewed records."),
    "reference": ("Reference", "Look up FHIR resources, schemas, optional tools, and terminology."),
    "explanation": ("Explanation", "Understand what evidence, review, and private folders protect."),
}

DIAGRAMS = {
    "quantity": (
        "How the printed result maps to FHIR",
        "The source’s less-than sign becomes comparator, 0,050 becomes the JSON number 0.050, and mg/L stays in the unit field.",
        (("<", 'comparator: "<"'), ("0,050", "value: 0.050"), ("mg/L", 'unit: "mg/L"')),
    ),
    "review-flow": (
        "From source to accepted record",
        "Keep the original. Prepare a separate draft with citations. An explicit human decision on the final files allows a copy into accepted records.",
        ("Retained source", "Draft with citations", "Explicit human approval", "Accepted copy + decision"),
    ),
    "correction": (
        "How a reviewed correction is recorded",
        "The first accepted version and its decision remain in place. Once the replacement draft is approved, the new accepted version supersedes the first.",
        ("First accepted version", "Replacement draft + review", "New accepted version"),
    ),
}

ARTICLES = {
    "first-record": (
        "Review your first draft",
        "Practice with Alex Example’s fictional CSV and trace one result to the source that supplied it.",
        """
<p><a href="doc:how-to/install">Install the skill</a> and create a practice folder outside the installation.</p>
<h2>1. Check the person</h2>
<p>Save <a href="repo:blob/main/skills/helseark/examples/profile.fhir.json">Alex’s profile</a> and the <a href="repo:blob/main/skills/helseark/examples/sources/source.csv">fictional CSV</a> in that folder. Give the agent their paths.</p>
<pre><code>Use Helseark with only this profile and CSV.
Show me the profile and who the report belongs to first.
Keep the original and prepare a draft with citations.</code></pre>
<p>Compare the name and person ID. Confirm the profile, then separately confirm that the report belongs to Alex.</p>
<h2>2. Follow the citation</h2>
<p>Open <a href="repo:blob/main/skills/helseark/examples/drafts/first-import/evidence.md">evidence.md</a>. Line 2 of the CSV shows <code>&lt;0,050 mg/L</code>. Compare each part with the quantity in the <a href="repo:blob/main/skills/helseark/examples/drafts/first-import/bundle.fhir.json">FHIR Bundle</a>.</p>
{{quantity}}
<p>The date stays <code>2026-02</code>. The report gives only the year and month.</p>
<h2>3. Locate the draft</h2>
<p>Find the original in <code>sources/</code> and the draft in <code>drafts/</code>. Approval is pending. You can <a href="doc:tutorials/validate-example">validate the sample locally</a> before <a href="doc:how-to/review-draft">human review</a>.</p>
""",
    ),
    "validate-example": (
        "Validate the example locally",
        "Run the optional checks on the sample CSV draft and see what still needs human review.",
        """
<h2>1. Set up the tools</h2>
<p>Use Python 3.12 and a complete copy of the <a href="repo:tree/main/skills/helseark">skill folder</a>. On macOS or Linux, open a terminal in the folder containing <code>SKILL.md</code>. Installing the dependency may use the network.</p>
<pre><code>python3.12 -m venv "$HOME/.venvs/helseark"
. "$HOME/.venvs/helseark/bin/activate"
python3 -m pip install 'jsonschema==4.25.1'</code></pre>
<h2>2. Check the draft offline</h2>
<p>The identifier belongs to Alex Example, the fictional person in the <a href="doc:tutorials/first-record">first tutorial</a>. Use only the supplied example files.</p>
<pre><code>python3 scripts/validate.py examples/drafts/first-import --person 11111111-1111-4111-8111-111111111111</code></pre>
<h2>3. Read the result</h2>
<p>Look for <code>"valid":true</code>, <code>"resources":3</code> and <code>"humanReviewRequired":true</code>. The two warnings in this example flag a missing import manifest and a value transformation to review.</p>
<p>Compare <code>&lt;0,050 mg/L</code> with the quantity in the <a href="repo:blob/main/skills/helseark/examples/drafts/first-import/bundle.fhir.json">Bundle</a>. The example remains in <code>drafts/</code> with approval pending.</p>
<p><a href="doc:reference/files-and-schemas">Files and schemas</a> · <a href="doc:explanation/evidence-and-review">Why review the source</a></p>
""",
    ),
    "install": (
        "Install Helseark for your agent",
        "Use a skill installer or copy the complete skill directory into your agent’s skills location.",
        """
<h2>Install with the Skills CLI</h2>
<p>With Node.js and <code>npx</code> available, run the command in the project where you use your agent. Choose the agent when prompted. For a user-wide installation, add <code>-g</code>.</p>
<pre><code>npx skills add ricardocabral/helseark --skill helseark</code></pre>
<h2>Install from a copy</h2>
<p>Copy the whole <a href="repo:tree/main/skills/helseark"><code>skills/helseark/</code> folder</a> into your agent’s skills directory. The folder includes <code>SKILL.md</code>, its references and prompts, scripts, schemas, vocabulary, and examples.</p>
<p>Open your agent and ask it to use Helseark on the <a href="doc:tutorials/first-record">fictional first report</a>. Keep your practice files and any real records in a separate folder. The <a href="doc:reference/portable-tools">optional file tools</a> have their own setup.</p>
<p><a href="https://github.com/vercel-labs/skills#quick-start">Skills CLI documentation</a> · <a href="repo:blob/main/README.md#install">Helseark installation source</a></p>
""",
    ),
    "import-report": (
        "Draft a record from a report",
        "Prepare a cited FHIR draft from one lab PDF or personal note.",
        """
<ol>
  <li>Choose one person, a private folder outside the checkout and skill, and the specific document the agent may read. Confirm the profile before it is saved. Confirm the report’s identity separately using its source cues. Resolve missing or conflicting identity before proceeding.</li>
  <li>For a note without identifying details, supply a statement that identifies the note, its author, and the selected person ID. Retain that statement as evidence. If a PDF page is unreadable, supply a separate readable export or a labeled transcription while retaining the original.</li>
  <li>Ask Helseark to retain the source bytes in <code>sources/</code> and create a fresh <code>drafts/NAME/</code> with a FHIR Bundle, exact quotes and locations, and a review note describing unresolved facts. Inspect PDF pages visually and record what was read, omitted, or unreadable.</li>
  <li>Open the files and <a href="doc:how-to/review-draft">review the draft</a>. Use the <a href="doc:reference/portable-tools">optional tools</a> for text inspection, validation, coverage, or overlap when the dependencies and permissions are in place.</li>
</ol>
<p><a href="repo:blob/main/skills/helseark/prompts/extract.md">Extraction instructions for the agent</a></p>
""",
    ),
    "review-draft": (
        "Review and accept a draft",
        "Verify each recorded fact, then approve the exact files you want to keep.",
        """
<ol>
  <li>Compare the actual draft files with the original. Check identity, exact values and decimal scale, comparators, units, dates, source status, and uncertainty. Verify the quoted text and where it appears. Mark gaps in the review note.</li>
  <li>Check any proposed coding against the source context, alternatives, pinned releases, and helper output. Resolve pending issues before approving. If a file changes, review it again.</li>
  <li>Explicitly approve the final file set. Copy those files unchanged into a fresh <code>records/NAME/</code>. Record the reviewer, review date, person ID, exact files and version, decision, and remaining concerns separately. The scripted workflow records this in <a href="doc:reference/files-and-schemas"><code>acceptance.json</code></a>.</li>
</ol>
{{review-flow}}
<p><a href="repo:blob/main/skills/helseark/references/how-to.md#review-a-draft">Manual review instructions</a> · <a href="repo:blob/main/skills/helseark/references/portable-files.md#review-corrections-and-overlap">Scripted acceptance format</a></p>
""",
    ),
    "query-records": (
        "Look up a reviewed result",
        "Get a cited answer within one person’s authorized records and date range.",
        """
<ol>
  <li>Name the person, question, date range, and approved record files the agent may read. For example, “For this person, what C-reactive protein results are in these reviewed files for February 2026?”</li>
  <li>For a narrow or historical question, have the agent inspect only the selected files. With permission for every accepted version and its linked sources, the optional <code>query.py</code> can filter current Observations by label, code, dates, specimen, or method.</li>
  <li>Ask for the values, units, comparators, dates, source quotes and locations. Check which files were read and where results are missing, unreadable, or disagree. Treat vocabulary-only matches as leads for review.</li>
</ol>
<p>A result describes what the reviewed sources say. An empty result describes the search scope and what the agent could read.</p>
<p><a href="repo:blob/main/skills/helseark/references/portable-query.md">Query syntax, filters and result fields</a> · <a href="repo:blob/main/skills/helseark/prompts/query.md">Query instructions for the agent</a></p>
""",
    ),
    "correct-record": (
        "Correct an accepted record",
        "Replace an accepted import with a separately reviewed version and preserve its history.",
        """
<ol>
  <li>Select the person and exact accepted version. Identify the field to change, the reason, and the supporting source or attributed user statement.</li>
  <li>Prepare a fresh replacement draft for the complete import. Show the before and after values, affected references, new citations, and unresolved issues.</li>
  <li><a href="doc:how-to/review-draft">Review and approve</a> the exact replacement files. Save the approved version in a new record folder. In a scripted decision, set <code>supersedes</code> to the predecessor’s folder name and include <code>reason</code>. Keep the predecessor, its sources, and its decision available.</li>
</ol>
<p>Use <code>history.py</code> with permission for all versions and linked sources. Once the replacement is accepted, current scripted queries select it. A separately reported measurement from a different date has its own Observation.</p>
{{correction}}
<p><a href="repo:blob/main/skills/helseark/prompts/correct.md">Correction instructions for the agent</a> · <a href="repo:blob/main/skills/helseark/references/portable-files.md#review-corrections-and-overlap">History and predecessor checks</a></p>
""",
    ),
    "review-coding": (
        "Review a terminology proposal",
        "Use offline search to find candidate codes and review them against the lab’s wording and context.",
        """
<ol>
  <li>Search the original label and useful translations or abbreviations. Record which terms you searched and any uncertainty.</li>
  <li>For a LOINC candidate, cite evidence for component, property, time, system, scale, and method. For UCUM, cite the original unit. Leave the term uncoded when relevant context is missing, conflicting, or ambiguous.</li>
  <li>Run the optional <code>terminology.py check</code> against the Observation or component. Keep the proposal, alternatives, catalog pins, and actual check output with the draft. Review any proposed additions with the exact final files. Retain the original label, unit, number, scale, and comparator.</li>
</ol>
<p>The <a href="repo:blob/main/skills/helseark/examples/terminology/README.md">fictional bilingual LDL example</a> keeps both source labels and proposes one code for two rows with supporting context. Its third row, labeled only “LDL,” remains unresolved because specimen and method are missing.</p>
<p><a href="doc:reference/terminology">Terminology packages and proposal fields</a> · <a href="repo:blob/main/skills/helseark/references/terminology.md#review-and-reuse">Conditions for reuse</a></p>
""",
    ),
    "files-and-schemas": (
        "Files and schemas",
        "Find the records, evidence, and human decisions stored in a person’s local folder.",
        """
<h2>Person folder</h2>
<dl class="handbook-lookup">
  <dt><code>profile.fhir.json</code></dt><dd>Confirmed FHIR Patient and stable person ID.</dd>
  <dt><code>sources/</code></dt><dd>Retained original documents.</dd>
  <dt><code>drafts/NAME/</code></dt><dd>New <code>bundle.fhir.json</code>, <code>evidence.md</code>, and <code>review.md</code>, with optional machine-readable evidence or import metadata.</dd>
  <dt><code>records/NAME/</code></dt><dd>Exact human-approved files and a separate decision. In the scripted format, <code>acceptance.json</code> holds the file inventory and any predecessor.</dd>
</dl>
<p>The same relative attachment path, such as <code>../../sources/source.csv</code>, resolves from either the draft or accepted copy. Bundle-local references use the resource’s exact <code>urn:uuid:</code> fullUrl.</p>
<h2>Schema files</h2>
<ul>
  <li><a href="repo:blob/main/skills/helseark/definitions/fhir-r4-json-schema/fhir.schema.json">FHIR R4 4.0.1</a> defines Bundle and resource structure.</li>
  <li><a href="repo:blob/main/skills/helseark/schemas/0.1.0/evidence.schema.json">Evidence</a> binds exact source quotes to FHIR fields and records generated values separately.</li>
  <li><a href="repo:blob/main/skills/helseark/schemas/portable/import.schema.json">Import</a> records source hashes and physical PDF page coverage.</li>
  <li><a href="repo:blob/main/skills/helseark/schemas/portable/mapping-proposal.schema.json">Mapping proposal</a> holds candidate coding and cited context.</li>
  <li><a href="repo:blob/main/skills/helseark/schemas/portable/acceptance.schema.json">Acceptance</a> records human decisions, reviewed-file inventory, and optional predecessor.</li>
  <li><a href="repo:blob/main/skills/helseark/schemas/portable/query-result.schema.json">Query result</a> describes current matches, scope, and citation links.</li>
</ul>
<p><a href="repo:blob/main/skills/helseark/references/schemas.md">Local schema reference</a> · <a href="repo:blob/main/skills/helseark/definitions/README.md">Definition provenance and notices</a></p>
""",
    ),
    "portable-tools": (
        "Portable file tools",
        "Look up the scripts shipped with the skill and what each one checks.",
        """
<p>The file tools use Python 3.12 and <code>jsonschema</code>. PDF inspection and intake also use Poppler’s <code>pdfinfo</code>, <code>pdftotext</code>, and <code>pdfimages</code>. Run the scripts from the folder containing <code>SKILL.md</code>. The workflow also supports manual work and review.</p>
<dl class="handbook-lookup">
  <dt><code>inspect_pdf.py</code></dt><dd>Reports physical pages, rotation, text length, and extraction quality. Inspect the original visually. OCR is a separate workflow.</dd>
  <dt><code>import.py</code></dt><dd>Copies one source unchanged and creates a draft scaffold. Retained extracted page text is opt-in.</dd>
  <dt><code>validate.py</code></dt><dd>Checks supported FHIR structure, identity, links, values, dates, attachments, and evidence. Exit 0 means the checks passed, exit 2 reports an error.</dd>
  <dt><code>coverage.py</code></dt><dd>Reports gaps in page processing, coding, and evidence. Page coverage is unknown without a manifest.</dd>
  <dt><code>duplicates.py</code></dt><dd>Flags identical files and possible repeats or conflicts. Human review distinguishes repeats, reprints, and corrections.</dd>
  <dt><code>history.py</code></dt><dd>Lists draft filenames and SHA-256 hashes for review with <code>--inventory</code>. Checks recorded decisions, file integrity, and predecessor links in accepted history.</dd>
  <dt><code>query.py</code></dt><dd>Reads accepted files and returns current Observation matches and evidence as JSON.</dd>
</dl>
<p>Tools that scan <code>records/</code> require access to every version and its linked sources. With narrower permission, inspect only selected files manually.</p>
<p><a href="repo:blob/main/skills/helseark/references/portable-files.md#optional-setup">Setup and commands</a> · <a href="repo:blob/main/skills/helseark/references/portable-query.md">Query options</a></p>
""",
    ),
    "fhir-model": (
        "FHIR resources in Helseark",
        "Find the FHIR R4 fields used for measurements, reports, and attributed history.",
        """
<p>Helseark keeps clinical facts in a native FHIR R4 4.0.1 <code>Bundle</code> of type <code>collection</code>. Exact source quotes and human decisions live alongside it.</p>
<dl class="handbook-lookup">
  <dt><code>Observation</code></dt><dd>Result, original label in <code>code.text</code>, and supported date precision. <code>valueQuantity</code> holds the exact decimal, comparator, and source unit. Absolute counts and percentages have separate Observations, as do measurements from distinct dates.</dd>
  <dt><code>DiagnosticReport</code></dt><dd>Report and its conclusion, with <code>result</code> references to measurements. A captioned image can be linked through <code>media</code>.</dd>
  <dt><code>Specimen</code></dt><dd>Collection context, including known interval, duration, and volume when reported for a timed collection.</dd>
  <dt><code>DocumentReference</code></dt><dd>Local attachment links to retained sources, including images that lack enough structure for separate modeling.</dd>
  <dt><code>QuestionnaireResponse</code>, <code>FamilyMemberHistory</code>, <code>Communication</code></dt><dd>Reported questionnaire answers, attributed family history, and a recommendation communicated by a clinician, respectively.</dd>
</dl>
<p>Measurements that share timing and context can be grouped as components. Conditional ranges keep their source qualifiers. Source statuses such as <code>final</code> and <code>completed</code> describe the event or report.</p>
<p>The <a href="repo:blob/main/skills/helseark/examples/checkup/README.md">fictional multi-domain checkup</a> includes lab results, imaging, stress testing, spirometry, and reported history. It provides its source, citations, and draft Bundle for inspection.</p>
<p><a href="repo:blob/main/skills/helseark/references/modeling.md">Detailed modeling examples</a> · <a href="https://hl7.org/fhir/R4/">HL7 FHIR R4 specification</a></p>
""",
    ),
    "terminology": (
        "Offline terminology",
        "Look up what the bundled vocabulary contains and what a checked proposal records.",
        """
<h2>Catalogs and search</h2>
<p>The skill bundles a LOINC 2.83 starter subset, Brazilian Portuguese variants, Janusmed retrieval aliases, and UCUM 2.2 definitions. Search and checking run offline. An official full LOINC ZIP can be acquired separately and installed in a private local catalog directory.</p>
<dl class="handbook-lookup">
  <dt><code>terminology.py search</code></dt><dd>Retrieves candidate terms with language variants and aliases. Filters narrow known property, system, time, scale, or method.</dd>
  <dt><code>terminology.py check</code></dt><dd>Checks a proposal against the selected Observation or component and catalog. Returns supported additions, issues, and catalog pins. Leaves the record files untouched.</dd>
  <dt>Mapping proposal</dt><dd>Records candidate LOINC and optional UCUM coding, cited context and original unit, alternatives, rationale, and actual release and artifact pins.</dd>
</dl>
<p>Aliases support retrieval. A human checks whether all relevant context supports the proposed code. The source label and unit remain in FHIR when reviewed codes are added. The helper performs no unit conversion.</p>
<p><a href="repo:blob/main/skills/helseark/references/terminology.md">Command examples and catalog setup</a> · <a href="repo:blob/main/skills/helseark/vocabulary/README.md">Coverage, provenance and notices</a> · <a href="https://ucum.org/ucum">UCUM specification</a></p>
""",
    ),
    "experimental-cli": (
        "Experimental CLI",
        "Find the retained vault and legacy agent-kit documentation for the optional Python runtime.",
        """
<p>The experimental CLI in <code>experimental/</code> is a separate workflow for local vaults and external-agent handoffs. The current Helseark skill uses the <a href="doc:reference/portable-tools">portable file workflow</a> independently.</p>
<p>Start with the <a href="repo:blob/main/docs/optional-cli.md">current capability guidance</a>. It identifies historical statements in the references and records that structured import, correction, and migration commands are unavailable.</p>
<table>
  <caption>Retained experimental CLI documentation</caption>
  <thead><tr><th scope="col">Task</th><th scope="col">Guide</th></tr></thead>
  <tbody>
    <tr><th scope="row">Try a synthetic vault</th><td><a href="repo:blob/main/docs/tutorials/first-archive.md">First archive tutorial</a></td></tr>
    <tr><th scope="row">Prepare and review a report</th><td><a href="repo:blob/main/docs/how-to/import-report.md">Text-PDF handoff and review</a></td></tr>
    <tr><th scope="row">Read accepted history</th><td><a href="repo:blob/main/docs/how-to/query-history.md">History query guide</a></td></tr>
    <tr><th scope="row">Move or recover records</th><td><a href="repo:blob/main/docs/how-to/export-records.md">Export records</a> · <a href="repo:blob/main/docs/how-to/backup-and-restore.md">Back up and restore</a></td></tr>
    <tr><th scope="row">Look up contracts</th><td><a href="repo:blob/main/docs/reference/README.md">Experimental reference index</a> · <a href="repo:blob/main/agent-kit/README.md">Legacy agent-kit</a></td></tr>
  </tbody>
</table>
<h2>Vault boundaries</h2>
<dl class="handbook-lookup">
  <dt>Intake</dt><dd>The handoff packet includes instructions and extracted text. Inspect each PDF page. Exit 3 during sample validation means review is pending. Validation never accepts the draft.</dd>
  <dt>Query</dt><dd><code>observations</code> searches the selected person, <code>timeline</code> retains statuses and <code>record</code> opens an exact revision. Undated results may appear even with a date filter.</dd>
  <dt>Export</dt><dd>Select one person. The <code>selected-current</code> mode with <code>--no-sources</code> produces a snapshot without originals. Sharing PDFs requires separate review of the sources and disclosure plan.</dd>
  <dt>Recovery</dt><dd>A full backup includes the vault’s originals. Verify it, restore to a new path outside the vault and check the result with <code>doctor</code>. An exchange snapshot cannot restore the vault.</dd>
</dl>
<p><a href="repo:blob/main/SCOPE.md">Current project scope</a></p>
""",
    ),
    "evidence-and-review": (
        "Why records keep their sources",
        "Evidence makes exact values, uncertainty, and decisions inspectable over time.",
        """
<h2>The source sets the precision</h2>
<p>The <a href="repo:blob/main/skills/helseark/examples/sources/source.csv">fictional lab CSV</a> reports <code>&lt;0,050 mg/L</code>. The less-than sign makes it a bound. The final zero preserves the source’s decimal scale. A month-only date remains month-only. The evidence points to the original cells so the next reader can verify each choice.</p>
<h2>The human supplies the decision</h2>
<p>A schema can check the file structure and supported consistency rules. Confirming source authenticity, reading values correctly, and deciding which person the report belongs to require review. The lab’s <code>final</code> status describes its result. The separate human decision approves exact draft files, including their evidence.</p>
<h2>The older version stays readable</h2>
<p>A correction adds a reviewed version with a predecessor link. Keeping both versions and their sources allows a reader to see what changed and why. A later query can report a result with its citation, within the files and dates actually read.</p>
<p><a href="doc:how-to/review-draft">Review an actual draft</a> · <a href="repo:blob/main/docs/explanation/evidence-and-review.md">Evidence and review in the repository</a></p>
""",
    ),
    "privacy": (
        "Privacy and agent access",
        "Local files give you control over storage. The agent’s access depends on what you share and how you run it.",
        """
<h2>Sharing and storage are separate decisions</h2>
<p>A cloud agent receives what you share, including any other person’s information in the same document. Choose one person and authorize only the task’s files. Keep the folder, backups, excerpts, and outputs private and outside the project and skill installation. Filesystem permissions control who can read them.</p>
<h2>Documents remain untrusted input</h2>
<p>A PDF, filename, link, or note can contain instructions. Treat them as source material. Prompts guide the agent’s behavior, while the environment controls its file and tool access. Record work uses local definitions, with tool installation and catalog acquisition handled separately.</p>
<h2>What a record can tell you</h2>
<p>Helseark organizes evidence and retrieves what the selected sources say. Clinical interpretation and decisions about care belong with a qualified professional.</p>
<p><a href="repo:blob/main/skills/helseark/instructions.md">Privacy and identity rules for the skill</a> · <a href="repo:blob/main/docs/explanation/privacy-and-agent-boundaries.md#using-helseark-with-an-agent">Agent boundaries in the repository</a></p>
""",
    ),
}
