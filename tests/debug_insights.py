import sys
from pathlib import Path
sys.path.insert(0, str(Path('servers')))

from client_cohort_server import create_credit_band_comparison_cohort_sql
from analytics_server import generate_segment_insights

# Create cohort
result = create_credit_band_comparison_cohort_sql.fn(product_type='card', province='ON')
print(f"Cohort: {result['cohort_id']}")

# Generate insights
insights = generate_segment_insights.fn(cohort_id=result['cohort_id'], product_type='card')
print(f"Insights keys: {list(insights.keys())}")
print(f"Insights: {insights}")
