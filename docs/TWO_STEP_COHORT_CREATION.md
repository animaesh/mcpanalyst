# Two-Step Cohort Creation Workflow

## Overview
The cohort creation system now supports a **preview-before-create** workflow that shows you exactly what clients will be included before actually creating the cohort.

## Why Use This Workflow?

1. **See the Logic**: Understand exactly what filters are being applied
2. **Verify the Size**: Make sure you're getting the right number of clients
3. **Review Statistics**: See segment distribution, province breakdown, age bands, etc.
4. **Check Sample Clients**: View a few example clients that match your criteria
5. **Avoid Mistakes**: Catch filtering errors before creating the cohort

## The Two-Step Process

### Step 1: Preview the Cohort

Call `preview_cohort()` with your desired filters:

```
preview_cohort(
    segment="Mass",
    province="ON",
    age_band="26-35",
    primary_bank_only=True,
    min_tenure_months=12
)
```

**You'll get back:**
- **Filter Logic**: Plain English explanation of what criteria are being applied
- **Cohort Size**: Total number of clients that match
- **Percentage**: What % of total clients this represents
- **Summary Statistics**:
  - Breakdown by segment
  - Breakdown by province
  - Breakdown by age band
  - Primary bank client count and percentage
  - Average tenure in months
- **Sample Clients**: First 5 clients that match (with key attributes)
- **Next Steps**: Example code showing how to create the cohort

### Step 2: Create the Cohort (If Satisfied)

If the preview looks good, call `create_cohort()` with:
- **The same filters** you used in preview
- **Plus** `cohort_name` (required)
- **Plus** `description` (optional but recommended)

```
create_cohort(
    cohort_name="Ontario Mass Young Primary",
    description="Mass segment in ON, age 26-35, primary bank, 12+ months tenure",
    segment="Mass",
    province="ON",
    age_band="26-35",
    primary_bank_only=True,
    min_tenure_months=12
)
```

**You'll get back:**
- Cohort ID (use this in other tools)
- Member count
- Filters applied
- Summary statistics
- Success message

## Available Filters

All filters are optional (no filters = all clients):

| Filter | Type | Description | Example Values |
|--------|------|-------------|----------------|
| `segment` | String | Client segment | `"Mass"`, `"Affluent"`, `"Premium"` |
| `province_group` | String | Geographic region | `"Atlantic"`, `"Quebec"`, `"Ontario"`, `"Prairies"`, `"BC"` |
| `province` | String | Specific province (2-letter) | `"ON"`, `"QC"`, `"BC"`, `"AB"` |
| `age_band` | String | Age range | `"18-25"`, `"26-35"`, `"36-50"`, `"51-65"`, `"66+"` |
| `primary_bank_only` | Boolean | Only primary bank clients | `True`, `False` |
| `min_tenure_months` | Integer | Minimum months of tenure | `12`, `24`, `36`, etc. |

**Note**: All filters use AND logic (all conditions must be true).

## Example Conversation Flow

**User**: "I want to create a cohort of Mass segment clients in Ontario who are aged 26-35"

**Assistant**: "Let me preview that cohort first to show you what we'll get."

*Calls `preview_cohort(segment="Mass", province="ON", age_band="26-35")`*

**Assistant**: "Great! Here's what the cohort would look like:
- 800 clients (8% of total)
- All Mass segment, all in Ontario, all aged 26-35
- 48% are primary bank clients
- Average tenure: 58 months
- Sample clients: C00123, C00456, C00789...

Would you like me to create this cohort?"

**User**: "Yes, please create it with the name 'Ontario Young Mass'"

*Calls `create_cohort(cohort_name="Ontario Young Mass", segment="Mass", province="ON", age_band="26-35")`*

**Assistant**: "Done! Created cohort_20251206_210350 with 800 members. You can now use this cohort_id in other analysis tools."

## Benefits

✅ **No Surprises**: See exactly what you're getting before creating
✅ **Catch Errors**: Spot filter mistakes ("Oops, I meant QC not BC")
✅ **Right-Size Cohorts**: Avoid cohorts that are too large or too small
✅ **Better Naming**: See the stats first, then choose a descriptive name
✅ **Faster Iteration**: Quickly try different filter combinations

## Tips

1. **Start Broad, Then Narrow**: Try fewer filters first, then add more
2. **Check the Percentage**: If you're getting 90%+ of clients, your filters may be too broad
3. **Use Descriptive Names**: Include key filters in the cohort name for easy reference
4. **Save Filters**: Note which filters worked well for future reference
5. **Sample Clients**: Review the sample to ensure they look right

## What If No Clients Match?

If `preview_cohort()` returns an error saying "No clients match", try:

1. **Remove one filter at a time** to see which is too restrictive
2. **Check for typos** in filter values (case-sensitive)
3. **Use broader filters** (e.g., `province_group` instead of `province`)
4. **Check available values** using `describe_client_schema()` tool
