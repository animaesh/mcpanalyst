# Performance Analytics Plan: Cohort-Based Time Series Views

## Data Overview

### Available Performance Data
- **Cards**: 8,000 accounts, 96,000 snapshots (12 months, monthly)
- **Mortgages**: 3,000 accounts, 36,000 snapshots (12 months, monthly)
- **Date Range**: 2024-01-01 to 2024-11-26
- **Granularity**: Monthly snapshots

### Card Performance Fields
```python
- account_id
- snapshot_date
- months_on_book
- current_balance
- credit_limit
- utilization_rate
- min_payment_due
- payment_amount
- days_past_due
- is_charged_off
- monthly_purchases
- monthly_cash_advances
- interest_charged
- fees_charged
```

### Mortgage Performance Fields
```python
- account_id
- snapshot_date
- months_on_book
- current_balance
- scheduled_payment
- actual_payment
- principal_paid
- interest_paid
- days_past_due
- is_charged_off
- current_property_value
- current_ltv
- prepayment_amount
- modification_flag
- forbearance_flag
```

---

## Performance View Categories

### 1. **Vintage Analysis** (Time-Since-Origination)
Track cohort performance by months on book (MOB).

**Use Cases:**
- Compare credit band vintage curves
- Identify early vs late stage risk patterns
- Detect origination quality issues

**Metrics by MOB:**
- Delinquency rates (30+, 60+, 90+ DPD)
- Charge-off rates (cumulative)
- Balance growth/attrition
- Utilization trends (cards)
- Prepayment rates (mortgages)

**View Structure:**
```python
{
  "cohort_id": "cohort_cmp_123",
  "segments": [
    {
      "segment_name": "Superprime",
      "vintage_curves": {
        "mob_1": {"dpd_30plus": 0.5, "avg_balance": 3811, "chargeoff_rate": 0.0},
        "mob_3": {"dpd_30plus": 0.8, "avg_balance": 3309, "chargeoff_rate": 0.0},
        "mob_6": {"dpd_30plus": 1.2, "avg_balance": 3699, "chargeoff_rate": 0.1},
        ...
      }
    }
  ]
}
```

---

### 2. **Calendar-Time Performance** (Point-in-Time Snapshots)
Track cohort performance at specific calendar dates.

**Use Cases:**
- Monitor current portfolio health
- Compare segments as-of specific dates
- Track seasonal patterns
- Trend analysis over time

**Metrics by Date:**
- Current delinquency rates
- Active account counts
- Average balances
- Payment behavior
- Loss rates

**View Structure:**
```python
{
  "cohort_id": "cohort_cmp_123",
  "segments": [
    {
      "segment_name": "Prime",
      "time_series": {
        "2024-01-31": {"active_accounts": 1073, "dpd_30plus": 2.1, "avg_balance": 4500},
        "2024-02-29": {"active_accounts": 1065, "dpd_30plus": 2.3, "avg_balance": 4650},
        ...
      }
    }
  ]
}
```

---

### 3. **Roll Rate Analysis** (Delinquency Transitions)
Track how accounts move between delinquency states.

**Use Cases:**
- Predict charge-offs
- Measure collection effectiveness
- Identify high-risk transitions

**Transition Matrix (Month-to-Month):**
```
From/To:  Current  30DPD  60DPD  90DPD  Chargeoff
Current:    95%      4%     0.5%   0.3%    0.2%
30DPD:      60%     25%     10%     4%      1%
60DPD:      40%     15%     20%    20%      5%
90DPD:      20%     10%     15%    40%     15%
```

**View Structure:**
```python
{
  "cohort_id": "cohort_cmp_123",
  "segment_name": "Subprime",
  "observation_period": "2024-01 to 2024-11",
  "roll_rates": {
    "current_to_30dpd": 4.2,
    "current_to_chargeoff": 0.3,
    "30dpd_cure_rate": 58.5,
    "60dpd_to_90dpd": 22.1,
    ...
  }
}
```

---

### 4. **Cohort Comparison Dashboard**
Side-by-side comparison of segments with key metrics.

**Use Cases:**
- Executive reporting
- Credit policy decisions
- Risk appetite assessment

**Key Comparisons:**
- Risk metrics (DPD, charge-offs)
- Profitability (revenue, losses)
- Behavioral metrics (utilization, prepayments)
- Growth metrics (balance trends)

**View Structure:**
```python
{
  "cohort_id": "cohort_cmp_123",
  "as_of_date": "2024-11-26",
  "segments": [
    {
      "segment_name": "Superprime",
      "metrics": {
        "active_accounts": 1450,
        "total_balance": 6750000,
        "dpd_30plus_rate": 0.8,
        "chargeoff_rate": 0.1,
        "avg_utilization": 18.5,
        "revenue_per_account": 245
      }
    },
    {
      "segment_name": "Prime", 
      "metrics": {...}
    }
  ],
  "insights": [
    "Superprime has 3.2pp lower delinquency than Prime",
    "Subprime charge-off rate is 12x higher than Superprime"
  ]
}
```

---

### 5. **Behavioral Segmentation** (Activity Patterns)
Segment cohorts by behavior, not just credit score.

**Segments:**
- **Transactors** (pay in full monthly)
- **Revolvers** (carry balance)
- **Inactive** (no activity)
- **Distressed** (high DPD)

**Use Cases:**
- Targeted marketing
- Risk-based pricing
- Collection strategies

**View Structure:**
```python
{
  "cohort_id": "cohort_cmp_123",
  "behavior_segments": {
    "transactors": {
      "count": 450,
      "avg_utilization": 8.2,
      "dpd_30plus": 0.2,
      "revenue_per_account": 85
    },
    "revolvers": {
      "count": 890,
      "avg_utilization": 45.6,
      "dpd_30plus": 2.1,
      "revenue_per_account": 420
    }
  }
}
```

---

### 6. **Loss Forecasting** (Forward-Looking)
Project future losses based on current performance.

**Use Cases:**
- Allowance calculations (CECL)
- Capital planning
- Portfolio stress testing

**Forecasting Methods:**
- Vintage-based extrapolation
- Roll rate modeling
- Survival analysis

**View Structure:**
```python
{
  "cohort_id": "cohort_cmp_123",
  "segment_name": "Prime",
  "forecast_horizon": "12 months",
  "projected_losses": {
    "base_case": 125000,
    "stressed_case": 187500,
    "probability_weighted": 142000
  },
  "loss_curve": {
    "month_1": 8500,
    "month_3": 25600,
    "month_6": 58900,
    ...
  }
}
```

---

## Implementation Priority

### Phase 1: Core Views (Week 1)
✅ **Must Have**
1. Vintage Analysis (MOB curves)
2. Calendar-Time Performance (point-in-time)
3. Cohort Comparison Dashboard

### Phase 2: Advanced Analytics (Week 2)
📊 **Should Have**
4. Roll Rate Analysis
5. Behavioral Segmentation

### Phase 3: Predictive (Week 3)
🔮 **Nice to Have**
6. Loss Forecasting
7. Stress testing scenarios

---

## Key Design Principles

### 1. **Segment-Aware**
Every view respects cohort segments (e.g., credit bands).

### 2. **Product-Agnostic**
Same view structure works for cards, mortgages, loans.

### 3. **Time-Flexible**
Support both vintage (MOB) and calendar-time (date) aggregations.

### 4. **Performance-Optimized**
Use DuckDB for time-series queries on Parquet files.

### 5. **Insight-Rich**
Auto-generate text insights with cross-segment comparisons.

---

## SQL Query Patterns

### Vintage Analysis (DuckDB)
```sql
-- Group by MOB across cohort segments
SELECT 
    cs.segment_name,
    p.months_on_book,
    COUNT(*) as account_count,
    AVG(CAST(p.current_balance AS FLOAT)) as avg_balance,
    SUM(CASE WHEN CAST(p.days_past_due AS INT) >= 30 THEN 1 ELSE 0 END) * 100.0 / COUNT(*) as dpd_30plus_rate
FROM 
    read_parquet('card_performance_snapshots.parquet') p
    INNER JOIN read_parquet('cohort_segments.parquet') cs 
        ON p.account_id = cs.account_id
WHERE 
    cs.cohort_id = 'cohort_cmp_123'
GROUP BY 
    cs.segment_name, p.months_on_book
ORDER BY 
    cs.segment_name, CAST(p.months_on_book AS INT)
```

### Calendar-Time Performance (DuckDB)
```sql
-- Group by snapshot date
SELECT 
    cs.segment_name,
    p.snapshot_date,
    COUNT(*) as active_accounts,
    AVG(CAST(p.utilization_rate AS FLOAT)) as avg_utilization,
    SUM(CASE WHEN p.is_charged_off = 'True' THEN 1 ELSE 0 END) * 100.0 / COUNT(*) as chargeoff_rate
FROM 
    read_parquet('card_performance_snapshots.parquet') p
    INNER JOIN read_parquet('cohort_segments.parquet') cs 
        ON p.account_id = cs.account_id
WHERE 
    cs.cohort_id = 'cohort_cmp_123'
GROUP BY 
    cs.segment_name, p.snapshot_date
ORDER BY 
    cs.segment_name, p.snapshot_date
```

---

## API Functions to Build

### Core Performance Views
```python
# 1. Vintage curves by MOB
get_vintage_performance(cohort_id, product_type) -> dict

# 2. Time series by calendar date
get_time_series_performance(cohort_id, product_type, start_date, end_date) -> dict

# 3. Latest snapshot comparison
get_current_cohort_performance(cohort_id, product_type, as_of_date) -> dict

# 4. Roll rate analysis
get_roll_rate_matrix(cohort_id, product_type, start_month, end_month) -> dict

# 5. Behavioral segmentation
get_behavioral_segments(cohort_id, product_type, as_of_date) -> dict

# 6. Generate performance insights
generate_performance_insights(cohort_id, product_type) -> dict
```

---

## Output Format Standards

### All Views Include:
```python
{
  "cohort_id": str,
  "product_type": str,
  "view_type": str,  # "vintage", "time_series", "roll_rate", etc.
  "generated_at": timestamp,
  "segments": [...],  # Segment-level data
  "insights": [...],  # Auto-generated insights
  "metadata": {
    "observation_period": str,
    "account_count": int,
    "data_quality_flags": []
  }
}
```

---

## Next Steps

1. **Prioritize**: Which view should we build first?
   - Recommend: **Vintage Analysis** (most common in risk analytics)

2. **Tool Selection**: 
   - Use DuckDB for time-series aggregations
   - Follow same pattern as cohort creation SQL optimization

3. **Testing**:
   - Use Ontario cards cohort for validation
   - Compare Superprime vs Subprime vintage curves

4. **Integration**:
   - Add to analytics_server.py
   - Leverage existing cohort_segments.parquet infrastructure

**Suggested First Implementation**: `get_vintage_performance()` - Shows how risk evolves over time for each credit band segment.

Which performance view should we build first?
