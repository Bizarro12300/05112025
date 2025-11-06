"""Export utilities for analysis results."""
import csv
import json
from datetime import datetime
from pathlib import Path
from typing import List

from radar.utils.log import get_logger

logger = get_logger(__name__)


def export_to_csv(opportunities: List[dict], output_path: Path) -> None:
    """
    Export opportunities to CSV.

    Args:
        opportunities: List of opportunity dicts
        output_path: Output file path
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, "w", newline="", encoding="utf-8") as f:
        if not opportunities:
            f.write("No opportunities found.\n")
            return

        fieldnames = [
            "rank",
            "topic_keyword",
            "score",
            "volume",
            "growth",
            "engagement",
            "complaint_ratio",
            "example_urls",
        ]

        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()

        for opp in opportunities:
            writer.writerow(
                {
                    "rank": opp.get("rank", 0),
                    "topic_keyword": opp.get("topic_keyword", ""),
                    "score": opp.get("score", 0),
                    "volume": opp.get("volume", 0),
                    "growth": opp.get("growth", 0),
                    "engagement": opp.get("engagement", 0),
                    "complaint_ratio": opp.get("complaint_ratio", 0),
                    "example_urls": "; ".join(opp.get("examples", [])[:3]),
                }
            )

    logger.info(f"Exported {len(opportunities)} opportunities to {output_path}")


def export_to_json(opportunities: List[dict], output_path: Path) -> None:
    """
    Export opportunities to JSON.

    Args:
        opportunities: List of opportunity dicts
        output_path: Output file path
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(
            {
                "generated_at": datetime.utcnow().isoformat(),
                "count": len(opportunities),
                "opportunities": opportunities,
            },
            f,
            indent=2,
            ensure_ascii=False,
        )

    logger.info(f"Exported {len(opportunities)} opportunities to {output_path}")


def export_to_markdown(opportunities: List[dict], output_path: Path) -> None:
    """
    Export opportunities to Markdown report.

    Args:
        opportunities: List of opportunity dicts
        output_path: Output file path
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)

    lines = []

    # Header
    lines.append("# Radar de Necesidades - Reporte de Oportunidades\n")
    lines.append(f"**Generado:** {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')}\n")
    lines.append(f"**Total de oportunidades:** {len(opportunities)}\n")
    lines.append("---\n")

    # Executive Summary
    lines.append("## Resumen Ejecutivo\n")
    if opportunities:
        top_3 = opportunities[:3]
        lines.append(
            "Las principales oportunidades detectadas son:\n"
        )
        for i, opp in enumerate(top_3, 1):
            lines.append(
                f"{i}. **{opp.get('topic_keyword', 'N/A')}** "
                f"(Score: {opp.get('score', 0):.1f})\n"
            )
    else:
        lines.append("No se encontraron oportunidades en el período analizado.\n")

    lines.append("\n---\n")

    # Top Opportunities
    lines.append("## Top 10 Oportunidades\n")
    lines.append(
        "| Rank | Tema/Keyword | Score | Volumen | Crecimiento | Engagement | Quejas % |\n"
    )
    lines.append("|------|-------------|-------|---------|-------------|------------|----------|\n")

    for opp in opportunities[:10]:
        lines.append(
            f"| {opp.get('rank', 0)} | "
            f"{opp.get('topic_keyword', 'N/A')} | "
            f"{opp.get('score', 0):.1f} | "
            f"{opp.get('volume', 0)} | "
            f"{opp.get('growth', 0):.2f}x | "
            f"{opp.get('engagement', 0):.2f} | "
            f"{opp.get('complaint_ratio', 0) * 100:.1f}% |\n"
        )

    lines.append("\n---\n")

    # Detailed Opportunities
    lines.append("## Oportunidades Detalladas\n")

    for i, opp in enumerate(opportunities[:10], 1):
        lines.append(f"### {i}. {opp.get('topic_keyword', 'N/A')}\n")
        lines.append(f"**Score:** {opp.get('score', 0):.1f}/100\n\n")

        # Metrics
        lines.append("**Métricas:**\n")
        lines.append(f"- Volumen: {opp.get('volume', 0)} menciones\n")
        lines.append(f"- Crecimiento: {opp.get('growth', 0):.2f}x\n")
        lines.append(f"- Engagement: {opp.get('engagement', 0):.2f}\n")
        lines.append(
            f"- Ratio de quejas: {opp.get('complaint_ratio', 0) * 100:.1f}%\n"
        )

        # Hypothesis
        if "hypothesis" in opp:
            lines.append(f"\n**Hipótesis de oportunidad:**\n{opp['hypothesis']}\n")

        # Examples
        if "examples" in opp and opp["examples"]:
            lines.append("\n**Ejemplos:**\n")
            for ex in opp["examples"][:3]:
                lines.append(f"- {ex}\n")

        lines.append("\n---\n")

    # Next Steps
    lines.append("## Siguientes Pasos\n")
    lines.append("1. Validar las oportunidades principales con usuarios potenciales\n")
    lines.append("2. Investigar competidores existentes para cada oportunidad\n")
    lines.append("3. Desarrollar MVPs (Minimum Viable Products) para las ideas más prometedoras\n")
    lines.append("4. Realizar análisis de mercado y viabilidad técnica\n")

    # Write to file
    with open(output_path, "w", encoding="utf-8") as f:
        f.writelines(lines)

    logger.info(f"Exported markdown report to {output_path}")
