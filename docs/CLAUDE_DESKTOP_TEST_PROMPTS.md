# Claude Desktop Test Prompts for Card Origination Profiling

## Important: Restarting Claude Desktop
**YES, you need to restart Claude Desktop** after adding or changing MCP server configurations. Claude Desktop only loads MCP servers at startup.

To restart:
1. Quit Claude Desktop completely (not just close the window - use File > Quit or right-click system tray icon > Quit)
2. Reopen Claude Desktop
3. The MCP servers will be loaded fresh with your changes

---

## Test Prompt 1: Categorical Grouping (Province)

```
I want to analyze card originations by province for high-value customers.

First, create a cohort of clients in the "Affluent" or "Premium" segments.

Then, use the card origination profiling tool to show me:
- How originations are distributed across provinces
- Average credit limits by province
- Approval rates by province
- Card type preferences by province

Group by: province
```

---

## Test Prompt 2: Continuous Grouping (Bureau Score)

```
I need to understand credit card originations by credit quality.

Using the existing cohort (or create one for all clients), profile card originations grouped by origination_bureau_score.

Show me:
- How many accounts fall into each credit score range
- Average credit limits for each score band
- Approval rates across the credit spectrum
- Which card types are popular in each score range

Group by: origination_bureau_score
```

---

## Test Prompt 3: Continuous Grouping (Credit Limit)

```
Analyze card originations by initial credit limit bands.

Create a cohort for Mass segment clients, then profile their originations grouped by initial_credit_limit.

I want to see:
- Distribution of accounts across credit limit bands
- Average APR for each limit band
- Approval rates by limit band
- Card types in each band

Group by: initial_credit_limit
```

---

## Test Prompt 4: Categorical Grouping (Card Type)

```
Compare origination characteristics across different card types.

For clients in Ontario and Quebec provinces:
1. Create a cohort
2. Profile originations grouped by card_type

Show me for each card type:
- Number of accounts
- Average credit limit
- Average APR
- Average bureau score at origination
- Approval rate

Group by: card_type
```

---

## Test Prompt 5: Continuous Grouping (APR)

```
I want to see how originations are priced across different APR ranges.

Create a cohort of all clients who opened cards in the last 12 months, then profile by origination_apr.

Show:
- Distribution across APR bands
- Credit limits for each APR range
- Bureau scores associated with each APR band
- Card types in each pricing tier

Group by: origination_apr
```

---

## Test Prompt 6: Categorical Grouping (Segment)

```
Profile card originations by customer segment (Mass, Affluent, Premium).

Create a cohort of all clients, then analyze originations grouped by segment.

For each segment show:
- Volume of originations
- Average credit limits
- APR ranges
- Approval rates
- Preferred card types

Group by: segment
```

---

## Test Prompt 7: Continuous Grouping (DTI)

```
Analyze originations by debt-to-income ratio.

For clients in BC and AB provinces:
1. Create a cohort
2. Profile originations by origination_dti

Show me:
- Account distribution across DTI bands
- Credit limits by DTI range
- APRs by DTI level
- Approval patterns

Group by: origination_dti
```

---

## Test Prompt 8: Multi-Step Analysis (Mixed Grouping)

```
I want to do a comprehensive origination analysis:

Step 1: Create a cohort for Premium segment clients

Step 2: Profile this cohort by province (categorical)
- Show origination volumes and characteristics by province

Step 3: Now profile the same cohort by origination_bureau_score (continuous)
- Show how credit quality varies within Premium segment

Step 4: Compare the insights from both groupings
- Are there provinces with better/worse credit quality?
- Do origination characteristics differ more by geography or credit score?

Use tools: create_cohort, get_card_origination_profile_by_cohort_segments (twice with different group_by)
```

---

## Test Prompt 9: Discover Available Measures

```
What fields can I use to profile card originations?

Show me:
- All categorical variables available for grouping
- All continuous variables that will be auto-binned
- Explain the difference and give examples of each

Use tool: get_available_origination_measures
```

---

## Test Prompt 10: Error Handling Test

```
Try to profile originations using an invalid field name: "invalid_field"

Then show me what fields are actually available.

This should demonstrate the error handling and helpful feedback.

Use tool: get_card_origination_profile_by_cohort_segments with group_by="invalid_field"
```

---

## Expected Tool Behavior

### For Categorical Fields (province, segment, card_type, channel, etc.):
- Uses raw values as-is
- Creates one segment per unique value
- No binning applied

### For Continuous Fields (bureau_score, credit_limit, APR, DTI, tenure):
- Automatically bins into meaningful ranges
- Binning rules:
  - **credit_limit**: $0-3K, $3K-5K, $5K-10K, $10K-20K, $20K-30K, $30K+
  - **APR**: <10%, 10-15%, 15-20%, 20-25%, 25%+
  - **bureau_score**: <600 (Subprime), 600-650, 650-700, 700-750, 750-800, 800+ (Exceptional)
  - **DTI**: <20%, 20-30%, 30-40%, 40-50%, 50%+
  - **tenure_months**: <6mo, 6-12mo, 12-24mo, 24-36mo, 36+mo

### For Each Segment, Tool Returns:
- Account count
- Approval rate
- Average credit limit (approved accounts)
- Average APR (approved accounts)
- Average bureau score at origination
- Average DTI at origination
- Card type distribution (% of accounts by card type)

---

## Quick Start Workflow

**Simplest test to verify everything works:**

```
Create a cohort for Affluent segment clients, then profile their card originations by province. Show me the summary for each province.
```

This single prompt will:
1. Use `create_cohort` from client-cohort server
2. Use `get_card_origination_profile_by_cohort_segments` from card-origination server
3. Test the cohort_id reference pattern across servers
4. Test categorical grouping (province)
5. Return comprehensive profile statistics
