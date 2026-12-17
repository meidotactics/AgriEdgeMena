# Soil-grown tomato nutrient screening

Use GET /assessments/nutrients/questions for C01-C04 and N01-N19.
Send option values to POST /assessments/nutrients. Multi-select fields use arrays.
The following example returns NR06 (possible magnesium-related symptoms).

```json
{
  "answers": {
    "C01": "tomato", "C02": "open_field",
    "N01": "yes", "N02": "older_lower", "N03": ["yellow"],
    "N04": ["between_veins"], "N05": "greener", "N06": "normal",
    "N09": "normal", "N11": ["none"],
    "N14": "adequately_moist", "N15": "normal"
  }
}
```

Show result.title and result.next_step (Arabic suffix _ar), context_warnings,
and missing_or_conflicting_fields. Use strict=true alongside answers to receive
HTTP 422 on validation issues. N14 and N15 must describe current root-zone
conditions on the same plant. Never substitute surface moisture.
For N18 use an interpreted soil test only. Use not_sure when untested.
The absence of N17 leaves salt stress unassessed.

The V4 questionnaire and output catalog live in backend/data/knowledge/nutrients.json.
The decision order in backend/agriedge/nutrients.py follows V4 sections 05-07.
Scope comes first, then water and alternative stress before symptom matching.
NR04-NR06 are evaluated independently. Multiple matches yield NR08.
Results are provisional pending expert review. Confirm suspected deficiencies
through appropriate tests and expert interpretation before treatment.
