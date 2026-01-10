import statistics
from typing import Counter

def build_monitoring_summary(reports):
    return {
        "period": {
            "start": min(r["timestamp"] for r in reports),
            "end": max(r["timestamp"] for r in reports),
            "total_queries": len(reports)
        },
        "quality_metrics": {
            "avg_results_per_query": statistics.mean(r["metrics"]["total_results"] for r in reports),
            "avg_top_score": statistics.mean(r["metrics"]["max_score"] for r in reports),
            "low_confidence_queries": sum(1 for r in reports if r["metrics"]["max_score"] < 0.7),
            "no_results_count": sum(1 for r in reports if r["metrics"]["total_results"] == 0)
        },
        "source_distribution": Counter(
            result["source"] 
            for report in reports 
            for result in report["retrieved"]
        )
    }