# Sample Prompts for Comparison Cohorts

## Prompt 1: Credit Band Comparison (Most Common Use Case)

```
I want to analyze BC mortgage holders and compare their performance across different credit bands. 

First, help me create a comparison cohort with these segments:
1. Superprime borrowers (bureau score 740+)
2. Prime borrowers (bureau score 660-739)  
3. Subprime borrowers (bureau score below 660)

For each segment, I need the mortgage account IDs that are:
- Located in BC (province = "BC")
- Currently active

Once the cohort is created, I want to see:
- Average mortgage balance by credit band
- Average delinquency rate by credit band
- Average origination LTV by credit band

This will help me understand if there are significant risk differences across credit tiers in the BC market.
```

---

## Prompt 2: Provincial Comparison

```
I need to compare card origination patterns across our three largest provinces: Ontario, Quebec, and British Columbia.

Create a comparison cohort with three segments:
1. Ontario card holders
2. Quebec card holders
3. BC card holders

For each province segment, include all credit card accounts originated in the last 12 months.

Then profile each segment by:
- Average initial credit limit
- Average APR at origination
- Distribution of card types (rewards, basic, premium)
- Approval rate trends

I want to understand if we're offering different terms by province and whether performance varies geographically.
```

---

## Prompt 3: Customer Segment Comparison

```
Compare our Mass vs Affluent customer segments in Ontario to understand product holding patterns.

Create a comparison cohort:
1. Mass segment clients in Ontario
2. Affluent segment clients in Ontario

For each segment, I need client IDs (not account IDs since this is client-level analysis).

Then show me:
- Average number of products per client
- % with mortgages
- % with credit cards
- % with both products
- Average total relationship balance

This will inform our cross-sell strategy by segment.
```

---

## Prompt 4: Vintage Comparison (Time-Based)

```
I want to compare mortgage origination cohorts across different time periods to see if underwriting quality has changed.

Create a comparison cohort with quarterly vintage segments:
1. Q1 2024 mortgage originations (Jan-Mar 2024)
2. Q2 2024 mortgage originations (Apr-Jun 2024)
3. Q3 2024 mortgage originations (Jul-Sep 2024)
4. Q4 2024 mortgage originations (Oct-Dec 2024)

Include all mortgage account IDs originated in each quarter.

Then compare:
- Average bureau score at origination
- Average LTV at origination
- Current delinquency rate for each vintage
- Average loan balance

This vintage analysis will show if risk profile is changing over time.
```

---

## Prompt 5: Multi-Dimensional Comparison (Advanced)

```
I want to do a complex comparison: High-risk vs Low-risk card holders, but ONLY in the Prairies region.

Create a comparison cohort with two segments:
1. High-risk Prairies cards: Prairies region + bureau score below 650
2. Low-risk Prairies cards: Prairies region + bureau score 700+

For each segment, get the credit card account IDs.

Then profile origination characteristics:
- Average credit limit granted
- Average APR
- Channel distribution (online vs branch)
- Promo flag percentage

And current performance:
- Average utilization rate
- Average delinquency rate
- Average balance

This will show if we're pricing and managing risk appropriately in this region.
```

---

## Prompt 6: Product Type Comparison

```
Compare credit cards vs mortgages for the same set of clients to understand portfolio composition.

For Mass segment clients in Ontario who have BOTH a card and a mortgage:
1. First, identify these clients (clients with both products)
2. Create a comparison cohort with two segments:
   - Segment 1: Their credit card accounts
   - Segment 2: Their mortgage accounts

Then compare:
- Average balance by product
- Average utilization/LTV by product
- Delinquency patterns by product
- Profitability by product

This helps understand which product is driving value in these dual-product relationships.
```

---

## Prompt 7: Channel Comparison

```
Compare card origination performance by acquisition channel.

Create a comparison cohort segmenting by channel:
1. Online originations
2. Branch originations
3. Partner/affiliate originations

Include all credit card accounts originated in 2024.

Then analyze:
- Approval rate by channel
- Average credit limit by channel
- APR distribution by channel
- 6-month delinquency rate by channel
- Average bureau score by channel

This will identify which channels are bringing in the best quality customers.
```

---

## Prompt 8: Age Band Comparison

```
Compare mortgage origination and performance across different age groups to inform lending strategy.

Create a comparison cohort with age band segments:
1. Young borrowers (18-35)
2. Middle-aged borrowers (36-50)
3. Mature borrowers (51-65)
4. Senior borrowers (66+)

Include all mortgage accounts originated in the last 24 months.

Show me:
- Average mortgage balance by age band
- Average LTV by age band
- Delinquency rate by age band
- Average bureau score by age band
- Primary bank percentage by age band

This will help us understand age-based risk patterns and opportunity.
```

---

## Template for Creating Your Own Prompt

```
I want to compare [WHAT YOU'RE ANALYZING] across [DIMENSION YOU'RE COMPARING].

Create a comparison cohort with [NUMBER] segments:
1. [SEGMENT 1 NAME]: [FILTER CRITERIA]
2. [SEGMENT 2 NAME]: [FILTER CRITERIA]
3. [SEGMENT 3 NAME]: [FILTER CRITERIA]
...

For each segment, I need [client_ids / account_ids / both].

Then show me:
- [METRIC 1]
- [METRIC 2]
- [METRIC 3]
...

This will help me [BUSINESS OBJECTIVE/DECISION YOU'RE TRYING TO MAKE].
```

---

## Tips for Effective Prompts

### ✅ DO:
- Be specific about filter criteria (province, score ranges, dates)
- State whether you need client IDs, account IDs, or both
- List the specific metrics you want to compare
- Explain the business context/decision you're informing
- Use descriptive segment names that include the key filter

### ❌ DON'T:
- Say "compare everything" (be specific about metrics)
- Forget to specify the time period if it matters
- Use vague segment names like "Group A" and "Group B"
- Create too many segments (3-5 is ideal, 2 is fine)
- Mix incompatible levels (client metrics vs account metrics)

---

## How Claude Will Respond

When you use these prompts, Claude will:

1. **Understand your comparison intent** from the prompt structure
2. **Use available tools** to filter data and get the relevant IDs:
   - Query mortgage/card origination servers for account IDs
   - Query client cohort server for client IDs
   - Apply your filter criteria
3. **Call `create_comparison_cohort()`** with your segments
4. **Return the cohort_id** for you to use
5. **Use the cohort_id** in analysis tools to generate comparison results
6. **Present results** organized by segment for easy comparison

You'll get output like:
```
✓ Comparison cohort created: cohort_cmp_20251206_214530

Segment Comparison Results:

Superprime (740+):
- 45 accounts
- Avg balance: $425,000
- Avg LTV: 68%
- Delinquency rate: 1.2%

Prime (660-739):
- 78 accounts
- Avg balance: $385,000
- Avg LTV: 72%
- Delinquency rate: 4.5%

Subprime (<660):
- 23 accounts
- Avg balance: $320,000
- Avg LTV: 78%
- Delinquency rate: 12.8%

Key Insight: Clear risk gradient across credit bands with 10x difference in delinquency between superprime and subprime.
```

---

## Start With This Simple Prompt

If you're trying this for the first time, start here:

```
I want to compare Mass segment clients vs Affluent segment clients, both in Ontario only.

Create a comparison cohort with two segments:
1. Mass segment - Ontario
2. Affluent segment - Ontario

I need client IDs for each segment.

Then show me summary statistics for each segment:
- Total clients
- Average tenure
- Primary bank percentage
- Age band distribution

This is just to test the comparison cohort functionality.
```

This will create a simple 2-segment comparison to verify everything works before doing more complex analysis!
