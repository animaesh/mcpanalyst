"""
Analytics MCP Server
Provides unified analytics tools for cross-product analysis and insights.
"""

from typing import Optional, List
from fastmcp import FastMCP

# Initialize FastMCP server
mcp = FastMCP("Analytics Server")


@mcp.tool()
def get_unified_segment_profiles(
    cohort_id: str,
    product_type: str,
    include_origination: bool = True,
    include_performance: bool = True,
    snapshot_date: Optional[str] = "2024-11-26"
) -> dict:
    """
    Get unified origination AND performance profiles for all segments in a comparison cohort.
    
    **This replaces 2+ individual tool calls with a single unified call.**
    Returns both origination and performance data in a consistent, aligned structure.
    
    Args:
        cohort_id: The comparison cohort ID (e.g., "cohort_cmp_20241206_123456")
        product_type: "card" or "mortgage"
        include_origination: Include origination profiles (default: True)
        include_performance: Include performance profiles (default: True)
        snapshot_date: Date for performance snapshot (default: "2024-11-26")
    
    Returns:
        Dictionary containing:
        - cohort_id: The cohort identifier
        - product_type: Product type analyzed
        - total_segments: Number of segments
        - segments: List of segment profiles, each containing:
            - segment_name: Name of the segment
            - account_count: Number of accounts
            - origination_profile: Origination metrics (if include_origination=True)
            - performance_profile: Performance metrics (if include_performance=True)
        - cross_segment_analysis: Comparative insights across segments
        - snapshot_date: Performance snapshot date (if applicable)
    
    Example:
        # Get complete profiles for Ontario credit card cohort:
        profiles = get_unified_segment_profiles(
            cohort_id="cohort_cmp_20241206_123456",
            product_type="card",
            include_origination=True,
            include_performance=True
        )
        
        # Access unified data:
        for segment in profiles['segments']:
            print(f"{segment['segment_name']}:")
            print(f"  Origination: {segment['origination_profile']['bureau_score']['avg']}")
            print(f"  Performance: {segment['performance_profile']['delinquency_rate_30plus']}%")
    """
    unified_segments = []
    
    # Get origination profiles
    origination_data = None
    if include_origination:
        if product_type == "card":
            from card_origination_server import get_card_origination_profile_for_comparison_cohort
            origination_data = get_card_origination_profile_for_comparison_cohort.fn(cohort_id)
        elif product_type == "mortgage":
            from mortgage_origination_server import get_mortgage_origination_profile_by_cohort_segments
            origination_data = get_mortgage_origination_profile_by_cohort_segments.fn(cohort_id)
        else:
            return {"error": f"Invalid product_type: {product_type}. Must be 'card' or 'mortgage'"}
    
    # Get performance profiles
    performance_data = None
    if include_performance:
        if product_type == "card":
            from card_performance_server import get_card_performance_profile_by_cohort_segments
            performance_data = get_card_performance_profile_by_cohort_segments.fn(cohort_id, snapshot_date)
        elif product_type == "mortgage":
            from mortgage_performance_server import get_mortgage_performance_profile_by_cohort_segments
            performance_data = get_mortgage_performance_profile_by_cohort_segments.fn(cohort_id, snapshot_date)
    
    # Merge data by segment
    if origination_data:
        for orig_segment in origination_data.get('segments', []):
            segment_name = orig_segment['segment_name']
            
            # Find matching performance segment
            perf_segment = None
            if performance_data:
                perf_segment = next(
                    (s for s in performance_data.get('segments', []) if s['segment_name'] == segment_name),
                    None
                )
            
            unified_segment = {
                "segment_name": segment_name,
                "account_count": orig_segment['account_count']
            }
            
            if include_origination:
                unified_segment["origination_profile"] = {
                    k: v for k, v in orig_segment.items() 
                    if k not in ['segment_name', 'account_count', 'filters']
                }
            
            if include_performance and perf_segment:
                unified_segment["performance_profile"] = {
                    k: v for k, v in perf_segment.items() 
                    if k not in ['segment_name', 'account_count', 'filters', 'snapshot_date']
                }
            
            unified_segments.append(unified_segment)
    
    elif performance_data:
        # Only performance data requested
        for perf_segment in performance_data.get('segments', []):
            unified_segments.append({
                "segment_name": perf_segment['segment_name'],
                "account_count": perf_segment['account_count'],
                "performance_profile": {
                    k: v for k, v in perf_segment.items() 
                    if k not in ['segment_name', 'account_count', 'filters', 'snapshot_date']
                }
            })
    
    # Generate cross-segment analysis
    cross_segment_analysis = _generate_cross_segment_insights(unified_segments, product_type)
    
    return {
        "cohort_id": cohort_id,
        "product_type": product_type,
        "total_segments": len(unified_segments),
        "segments": unified_segments,
        "cross_segment_analysis": cross_segment_analysis,
        "snapshot_date": snapshot_date if include_performance else None,
        "message": f"Retrieved unified profiles for {len(unified_segments)} segments"
    }


def _generate_cross_segment_insights(segments: List[dict], product_type: str) -> dict:
    """
    Generate comparative insights across segments.
    """
    insights = {
        "key_differences": [],
        "anomalies": [],
        "risk_gradient": {}
    }
    
    if not segments or len(segments) < 2:
        return insights
    
    # Analyze origination differences
    if segments[0].get('origination_profile'):
        # Extract bureau scores (handle both field name formats)
        bureau_scores = []
        for s in segments:
            bureau_data = s['origination_profile'].get('bureau_score_stats', s['origination_profile'].get('bureau_score', {}))
            if bureau_data:
                bureau_scores.append(bureau_data.get('average', bureau_data.get('avg', 0)))
        
        if bureau_scores and any(bureau_scores):
            insights['bureau_score_range'] = {
                "min": min(bureau_scores),
                "max": max(bureau_scores),
                "spread": max(bureau_scores) - min(bureau_scores)
            }
            
            if product_type == "card":
                credit_limits = []
                for s in segments:
                    limit_data = s['origination_profile'].get('credit_limit', {})
                    if limit_data:
                        credit_limits.append(limit_data.get('avg', 0))
                
                if credit_limits and any(credit_limits):
                    insights['credit_limit_variance'] = {
                        "min": min(credit_limits),
                        "max": max(credit_limits),
                        "spread": max(credit_limits) - min(credit_limits)
                    }
            elif product_type == "mortgage":
                loan_amounts = []
                for s in segments:
                    loan_data = s['origination_profile'].get('loan_amount_stats', s['origination_profile'].get('loan_amount', {}))
                    if loan_data:
                        loan_amounts.append(loan_data.get('average', loan_data.get('avg', 0)))
                
                if loan_amounts and any(loan_amounts):
                    insights['loan_amount_variance'] = {
                        "min": min(loan_amounts),
                        "max": max(loan_amounts),
                        "spread": max(loan_amounts) - min(loan_amounts)
                    }
    
    # Analyze performance differences
    if segments[0].get('performance_profile'):
        # Extract delinquency rates (handle both dict and float formats)
        dpd_30_rates = []
        for s in segments:
            dpd_rate = s['performance_profile'].get('delinquency_rate_30plus')
            if dpd_rate is None:
                # Try mortgage format
                dpd_dict = s['performance_profile'].get('delinquency_rates', {})
                dpd_rate = dpd_dict.get('dpd_30_plus', {}).get('rate', 0)
            dpd_30_rates.append(dpd_rate)
        
        if dpd_30_rates and any(dpd_30_rates):
            insights['risk_gradient']['dpd_30plus'] = {
                "best": min(dpd_30_rates),
                "worst": max(dpd_30_rates),
                "spread": max(dpd_30_rates) - min(dpd_30_rates)
            }
            
            # Flag anomalies (e.g., inverse risk gradient)
            if len(dpd_30_rates) >= 3:
                # Expected: higher credit quality = lower delinquency
                # If superprime has higher DPD than subprime, that's an anomaly
                if dpd_30_rates[0] > dpd_30_rates[-1]:
                    insights['anomalies'].append({
                        "type": "inverse_risk_gradient",
                        "description": f"Highest credit segment has higher delinquency ({dpd_30_rates[0]:.2f}%) than lowest credit segment ({dpd_30_rates[-1]:.2f}%)",
                        "severity": "medium"
                    })
        
        # Extract charge-off rates (handle both dict and float formats)
        charge_off_rates = []
        for s in segments:
            co_rate = s['performance_profile'].get('charge_off_rate', 0)
            if isinstance(co_rate, dict):
                charge_off_rates.append(co_rate.get('rate', 0))
            else:
                charge_off_rates.append(co_rate)
        
        if charge_off_rates and any(charge_off_rates):
            insights['risk_gradient']['charge_offs'] = {
                "best": min(charge_off_rates),
                "worst": max(charge_off_rates),
                "spread": max(charge_off_rates) - min(charge_off_rates)
            }
    
    return insights


@mcp.tool()
def generate_segment_insights(
    cohort_id: str,
    product_type: str
) -> dict:
    """
    Automatically generate text insights about segment differences and patterns.
    
    Args:
        cohort_id: The comparison cohort ID
        product_type: "card" or "mortgage"
    
    Returns:
        Dictionary containing:
        - insights: List of text insights
        - recommendations: List of recommended actions
        - key_metrics: Summary of key comparative metrics
    
    Example:
        insights = generate_segment_insights(
            cohort_id="cohort_cmp_20241206_123456",
            product_type="card"
        )
        
        for insight in insights['insights']:
            print(f"• {insight}")
    """
    # Get unified profiles
    unified_data = get_unified_segment_profiles.fn(
        cohort_id=cohort_id,
        product_type=product_type,
        include_origination=True,
        include_performance=True
    )
    
    insights_list = []
    recommendations = []
    key_metrics = {}
    
    segments = unified_data.get('segments', [])
    cross_analysis = unified_data.get('cross_segment_analysis', {})
    
    # Bureau score insights
    if 'bureau_score_range' in cross_analysis:
        score_range = cross_analysis['bureau_score_range']
        insights_list.append(
            f"Bureau scores range from {score_range['min']:.0f} to {score_range['max']:.0f} "
            f"(spread of {score_range['spread']:.0f} points)"
        )
    
    # Credit limit / loan amount insights
    if product_type == "card" and 'credit_limit_variance' in cross_analysis:
        limit_var = cross_analysis['credit_limit_variance']
        if limit_var['spread'] < 500:
            insights_list.append(
                f"Credit limits are remarkably consistent across segments "
                f"(${limit_var['min']:,.0f} - ${limit_var['max']:,.0f}), "
                f"suggesting uniform underwriting regardless of credit band"
            )
        key_metrics['credit_limit_spread'] = limit_var['spread']
    
    if product_type == "mortgage" and 'loan_amount_variance' in cross_analysis:
        loan_var = cross_analysis['loan_amount_variance']
        insights_list.append(
            f"Loan amounts vary by ${loan_var['spread']:,.0f} across segments"
        )
        key_metrics['loan_amount_spread'] = loan_var['spread']
    
    # Risk gradient insights
    if 'risk_gradient' in cross_analysis:
        risk_grad = cross_analysis['risk_gradient']
        if 'dpd_30plus' in risk_grad:
            dpd_spread = risk_grad['dpd_30plus']['spread']
            if dpd_spread < 1.0:
                insights_list.append(
                    f"Delinquency rates are unusually flat across credit bands "
                    f"({dpd_spread:.2f}pp spread), indicating credit score may not be a strong "
                    f"predictor of performance for this portfolio"
                )
                recommendations.append("Consider additional risk factors beyond bureau score")
            elif dpd_spread > 5.0:
                insights_list.append(
                    f"Strong risk gradient detected ({dpd_spread:.2f}pp spread in 30+ DPD), "
                    f"confirming bureau score as effective risk discriminator"
                )
            
            key_metrics['delinquency_spread'] = dpd_spread
    
    # Anomaly insights
    for anomaly in cross_analysis.get('anomalies', []):
        insights_list.append(f"⚠️  ANOMALY: {anomaly['description']}")
        if anomaly['type'] == 'inverse_risk_gradient':
            recommendations.append("Investigate why higher credit segments underperform")
    
    # Segment-specific insights
    if len(segments) >= 2:
        first_seg = segments[0]
        last_seg = segments[-1]
        
        # Compare account counts
        if first_seg['account_count'] > last_seg['account_count'] * 2:
            insights_list.append(
                f"Portfolio is heavily skewed toward {first_seg['segment_name']} "
                f"({first_seg['account_count']} vs {last_seg['account_count']} accounts)"
            )
    
    return {
        "cohort_id": cohort_id,
        "product_type": product_type,
        "insights": insights_list,
        "recommendations": recommendations,
        "key_metrics": key_metrics,
        "total_insights": len(insights_list)
    }


if __name__ == "__main__":
    mcp.run()
