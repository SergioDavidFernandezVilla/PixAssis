import datetime
import statistics

def build_retrieval_report(query, results, ground_truth_ids=None):
    scores = [r.score for r in results]
    
    report = {
        "query": query,
        "timestamp": datetime.now().isoformat(),
        
        # Métricas de calidad
        "metrics": {
            "total_results": len(results),
            "avg_score": sum(scores) / len(scores) if scores else 0,
            "max_score": max(scores) if scores else 0,
            "min_score": min(scores) if scores else 0,
            "score_variance": statistics.variance(scores) if len(scores) > 1 else 0,
            "score_gap": scores[0] - scores[1] if len(scores) > 1 else 0  # brecha entre top 2
        },
        
        # Resultados detallados
        "retrieved": [
            {
                "rank": idx + 1,
                "id": r.id,
                "score": round(r.score, 4),
                "source": r.metadata["source_id"],
                "version": r.metadata["version"],
                "preview": r.text[:200] if r.text else "",
                "length": len(r.text)
            }
            for idx, r in enumerate(results)
        ]
    }
    
    # Si tienes ground truth para evaluar precisión
    if ground_truth_ids:
        retrieved_ids = {r.id for r in results}
        report["metrics"]["precision_at_k"] = len(retrieved_ids & ground_truth_ids) / len(results) if results else 0
        report["metrics"]["recall"] = len(retrieved_ids & ground_truth_ids) / len(ground_truth_ids) if ground_truth_ids else 0
    
    return report