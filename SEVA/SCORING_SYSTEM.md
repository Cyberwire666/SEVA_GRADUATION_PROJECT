# SCORING SYSTEM – SEVA

## 1. Purpose of the Scoring System

The Scoring System is the analytical core of SEVA.  
Its job is to take an enriched employee dataset and convert it into measurable social engineering exposure scores.

In simple terms, the scoring system answers this question:

**"Based on the public information available about an employee, how exposed is this person to social engineering attacks?"**

This stage corresponds to the vulnerability analysis and reporting phases in the project proposal, where the system is expected to rank employees and provide useful output for defensive awareness and mitigation planning.

---

## 2. What the Scoring System Takes as Input

The scoring pipeline currently starts from an **enriched employee CSV**.

Example:

```text
data/outputs/tesla_staff_enriched.csv
```

This file is expected to contain public-profile-related data such as:

- employee identity fields
- profile metadata
- role/headline/job title
- contact surface indicators
- experience and narrative fields
- technical/public footprint fields
- external exposure indicators

### Important current note
At the current stage, the original dataset may contain **email guess values** rather than verified real employee emails.

This is an important limitation to mention in the meeting:

- currently, some pipelines rely on `email_guess`
- later improvement will focus on replacing guessed email patterns with stronger, more direct, or more reliable email inference / extraction logic
- therefore, the scoring system is already functional, but some upstream enrichment fields can still be improved

---

## 3. High-Level Pipeline Flow

The scoring flow currently goes through these stages:

```text
Enriched CSV
→ Input Validation
→ Normalization
→ Data Quality Flags
→ Feature Engineering
→ Subscores
→ Final Exposure Score
→ Confidence Score
→ Severity Band
→ Explanations + Recommendations
→ Analytics + Final Outputs
```

This architecture matches the team task breakdown, where the scoring subsystem is built as an end-to-end flow from schema and quality handling to final reporting.

---

## 4. Main Structure of the Scoring System

The refactored structure places the scoring logic inside:

```text
src/seva/scoring/
```

### Main files

- `pipeline.py`
- `schema.py`
- `normalization.py`
- `quality.py`
- `features_a.py`
- `features_role.py`
- `features_narrative.py`
- `features_technical.py`
- `features_external.py`

### Config files

Stored in:

```text
config/scoring/
```

Main config files:
- `canonical_input_schema.json`
- `role_taxonomy.csv`
- `scored_output_schema.json`

This is better than the earlier `task1/task2/task3/...` layout because it makes the scoring subsystem modular and scalable instead of tying execution to team task folders.

---

## 5. How Execution Starts

### CLI entry
The scoring flow is triggered from the CLI menu.

The user chooses:

```text
4) Run scoring system
```

That menu function is:

```python
run_scoring_flow()
```

### Inside `run_scoring_flow()`
The CLI asks for:
- enriched employee CSV path
- optional output directory

Then it calls:

```python
run_scoring_pipeline(input_csv=input_file, output_dir=output_dir or None)
```

So the CLI does not do the scoring itself.  
It only collects arguments and forwards them to the scoring pipeline.

---

## 6. Core Runtime Function

The main runtime entrypoint is:

```python
run_scoring_pipeline(...)
```

This is the central orchestrator.

Its responsibilities are:

1. resolve project paths
2. detect company name from the input file name
3. create company-specific output folders
4. load config/schema/taxonomy
5. read the input CSV
6. run all scoring stages in order
7. save intermediate and final outputs
8. return summary metadata to the CLI

---

## 7. Company Name Handling

The company name is extracted from the input CSV file name.

Example:

```text
tesla_staff_enriched.csv → tesla
```

This is done so that output artifacts are automatically grouped by company.

### Output structure
The scoring output is organized like this:

```text
Scoring_System/
└── output/
    └── tesla/
        ├── intermediate/
        └── final/
```

### Why this matters
This structure helps keep:
- all intermediate files together
- all final deliverables together
- each company fully isolated in its own folder

This makes the system cleaner and more scalable.

---

## 8. Stage-by-Stage Explanation

# 8.1 Input Validation

### Goal
Check that the input dataset contains the expected fields.

### Main idea
Before scoring starts, the system validates whether required columns exist and whether basic types are acceptable.

### Why it matters
If the input data is malformed, downstream feature engineering and scoring can become misleading or fail.

### Output
A validation report is generated and saved in the final outputs.

---

# 8.2 Normalization

### Goal
Convert raw values into a more consistent machine-readable form.

### Examples
Normalization may include:
- trimming whitespace
- standardizing booleans
- cleaning numeric fields
- preparing list-like and text-like columns
- harmonizing missing values

### Why it matters
The same information can appear in multiple inconsistent forms.  
Normalization makes later feature extraction more stable.

---

# 8.3 Employee Key Creation

### Goal
Create one unified identifier across all scoring stages.

### Logic
The system builds a common `employee_key` from:

- `profile_id`
- or `urn`
- or `name`

### Why it matters
Different files and stages may rely on different identifiers.  
Without a unified key, joins become unstable and rows can mismatch.

This was one of the key integration issues that had to be solved.

---

# 8.4 Data Quality Flags

### Goal
Assess how reliable and complete each employee record is.

### Why it matters
Not every record contains enough evidence to produce a strong score.  
So the system tracks quality-related indicators such as:
- completeness
- suspicious non-person records
- headless or weak-profile records
- low-quality cases

### Output
A `quality_flags` dataset and a data quality report.

This quality layer is later used in confidence scoring.

---

# 8.5 Feature Engineering

This is the largest stage.

It translates raw employee profile data into meaningful scoring features.

## A. Identity Exposure Features
Measure how much identity-related information is publicly visible.

Typical signals:
- rich identity information
- profile completeness
- visible background/public profile richness

## B. Contact Surface Features
Measure how easy it is to contact the employee directly.

Typical signals:
- contact-like indicators
- public reachability
- exposed contact surface

## C. Social Reach Features
Measure public visibility and reach.

Typical signals:
- followers
- visibility
- public social footprint

## D. Role Features
Measure how sensitive the employee’s organizational role is.

Typical signals:
- role family
- seniority
- executive/management markers
- department relevance

## E. Narrative / Pretextability Features
Measure how much public narrative is available to build believable social engineering pretexts.

Typical signals:
- experience history
- career story richness
- education and certification richness
- multilingual/public references

## F. Technical Targeting Features
Measure whether the employee is attractive for technical phishing or pretexting.

Typical signals:
- cloud / security / devops / infrastructure indicators
- technical profile density
- public technical footprint

## G. External Exposure Features
Measure exposure from breach-like or external public sources.

Typical signals:
- breach count
- exposed credentials indicators
- public external profiles

---

## 9. Subscore Calculation

Once features are built, the system maps them into domain-level subscores.

These include:

- `identity_exposure_subscore`
- `contactability_subscore`
- `social_reach_subscore`
- `org_sensitivity_subscore`
- `authority_subscore`
- `pretextability_subscore`
- `technical_targeting_subscore`
- `external_exposure_subscore`

### Scale
These are normalized into a 0–100 style range.

### Important implementation note
Part of the integration work included fixing score inflation problems.  
For example, role-related scoring had to be normalized correctly so that values did not become unrealistically large.

---

## 10. Final Exposure Score

The final overall exposure score is computed as a weighted aggregation of subscores.

### Domain weights currently used

- Contactability: 25%
- Technical Targeting: 20%
- External Exposure: 20%
- Pretextability: 15%
- Organizational Sensitivity: 5%
- Authority: 5%
- Identity Exposure: 5%
- Social Reach: 5%

### Interpretation
This means the system currently gives more importance to:
- how reachable the employee is
- how attractive they are from a technical targeting perspective
- how much external exposure they have
- how easy it is to build believable pretexts around them

This weighting can be recalibrated later.

---

## 11. Confidence Score

The system does not only score exposure.  
It also estimates how reliable the score is.

### Confidence is based on
- data completeness
- quality flags
- missing evidence penalties
- suspected non-person/headless indicators
- feature coverage

### Why this matters
A high exposure score with weak data should not be treated exactly like a high exposure score backed by rich data.

So the system separates:
- **risk level**
- **confidence in that risk**

---

## 12. Severity Bands

After overall score calculation, employees are classified into severity bands.

Current ranges:

- 0–24 → Low
- 25–49 → Moderate
- 50–74 → High
- 75–100 → Critical

Additionally, the system can mark a caution/review-required state when:
- score is high
- but confidence is low

This helps avoid over-trusting weak evidence.

---

## 13. Explanations

The system does not stop at producing numbers.

It also generates explanation text.

### What explanations do
For each employee, the system identifies the top risk drivers and produces readable explanation text describing why that employee scored high or low.

Example logic:
- take top contributing subscores
- rank the strongest drivers
- generate human-readable explanation text

This is important because a supervisor or analyst usually wants more than a number.

---

## 14. Remediation Mapping

The scoring output also includes recommendation-oriented logic.

### Main idea
Each dominant risk driver is mapped to a remediation action.

Examples:
- high contactability → reduce public contact exposure
- high external exposure → monitor breaches and remove sensitive exposure
- high pretextability → simplify public narrative
- high authority → awareness and trust-targeting training

This makes the system more useful from a defensive perspective.

---

## 15. Analytics

The pipeline also produces organization-level analytics.

### Current examples
- total employees scored
- average score
- max/min score
- severity distribution
- score percentiles

This provides a managerial view beyond individual employee profiles.

---

## 16. Output Files

The scoring system currently generates two classes of outputs.

## A. Intermediate Outputs
Stored in:

```text
Scoring_System/output/<company>/intermediate/
```

Examples:
- normalized employees
- quality flags
- feature datasets
- subscores

## B. Final Outputs
Stored in:

```text
Scoring_System/output/<company>/final/
```

Examples:
- final scored employees
- explanation file
- remediation file
- validation report
- data quality report
- population analytics
- run metadata

### Why this structure is useful
It keeps:
- processing artifacts separate
- final deliverables clean
- company-specific results isolated

---

## 17. Current Limitations

This is important to mention honestly in the meeting.

### 1. Upstream enrichment is still evolving
The scoring system is working, but the quality of some scoring depends on the quality of the enrichment stage.

### 2. Email values may still include guessed formats
At the moment, part of the upstream dataset may rely on `email_guess` rather than verified employee email values.

### 3. Weights are currently heuristic
The score weighting is functional and explainable, but can be improved later through tuning or evaluation.

### 4. More reporting / visualization can still be added
The current system produces structured artifacts, but can later be extended with dashboards, charts, and more polished reporting.

---

## 18. Improvements Planned

These are strong points to mention as future work.

### Planned technical improvements
- improve enrichment quality before scoring
- reduce reliance on guessed email patterns
- improve data validation and schema strictness
- add stronger scoring calibration
- export better Excel-style analyst reports
- add dashboards / visualizations
- expose scoring config more cleanly for tuning

### Planned architecture improvements
- keep scoring fully modular under `src/seva/scoring`
- expand test coverage
- improve automation and packaging
- possibly add API or dashboard layer later

---

## 19. What Was Improved in the Integration / Refactor Work

This is useful if you want to explain what changed technically.

### Main improvements already achieved
- unified employee linking through `employee_key`
- fixed output-folder organization by company
- separated `intermediate` and `final` outputs
- made scoring outputs easier to read
- improved CLI integration
- added company-aware naming
- moved toward a cleaner modular scoring structure
- reduced dependence on team task folders as runtime architecture

---

## 20. Short Oral Explanation for the Meeting

You can say this:

> The scoring system is the analytical core of SEVA.  
> It starts from an enriched employee CSV, validates and normalizes the data, builds quality flags, then extracts multiple risk-related feature groups such as identity exposure, contactability, social reach, role sensitivity, pretextability, technical targeting, and external exposure.  
> These features are converted into normalized subscores, then aggregated into a final exposure score using weighted logic.  
> After that, the system calculates a confidence score, assigns a severity band, generates explanations and recommendations, and finally saves both intermediate and final outputs in a company-specific folder structure.  
> At the current stage, the system is already functional, but some upstream fields, especially the email-guessing part, can still be improved in later iterations.

---

## 21. Ultra-Short Version If the Doctor Wants a Fast Summary

> We take an enriched employee dataset, clean it, convert it into risk features, compute subscores and a final exposure score, attach confidence and severity, then generate explanations and final reporting artifacts. The current system works end-to-end, and the next improvement is mainly to strengthen upstream enrichment quality, especially around guessed email fields.
