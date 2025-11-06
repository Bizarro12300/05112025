"""Radar CLI - Main command-line interface."""
import asyncio
from pathlib import Path
from typing import List, Optional

import typer
from rich import print as rprint
from rich.console import Console
from rich.table import Table
from sqlalchemy import select

from radar.analysis.export import export_to_csv, export_to_json, export_to_markdown
from radar.analysis.hits import format_hits_for_display, generate_hits
from radar.analysis.signals import OpportunityScorer, process_item_signals
from radar.config import get_settings
from radar.db import close_db, get_session, init_db, reset_db
from radar.ingest.base import Provider
from radar.ingest.github_issues import GitHubIssuesProvider
from radar.ingest.gtrends import GoogleTrendsProvider
from radar.ingest.producthunt_api import ProductHuntProvider
from radar.ingest.reddit_api import RedditAPIProvider
from radar.ingest.stackoverflow_api import StackOverflowProvider
from radar.models import Ingestion, Item, Keyword, Signal
from radar.nlp.topics import TopicModeler
from radar.utils.log import get_logger, setup_logging
from radar.utils.time import parse_since_until, parse_time_window

app = typer.Typer(help="Radar de Necesidades CLI - Detecta oportunidades de apps")
console = Console()

# Setup logging
setup_logging()
logger = get_logger(__name__)


# ============================================================================
# Database Commands
# ============================================================================


db_app = typer.Typer(help="Database management commands")
app.add_typer(db_app, name="db")


@db_app.command("init")
def db_init():
    """Initialize database."""
    asyncio.run(_db_init())


async def _db_init():
    """Initialize database (async)."""
    rprint("[yellow]Initializing database...[/yellow]")
    await init_db()
    rprint("[green]✓ Database initialized[/green]")


@db_app.command("reset")
def db_reset(
    confirm: bool = typer.Option(
        False, "--confirm", help="Confirm database reset (deletes all data)"
    ),
):
    """Reset database (WARNING: deletes all data)."""
    if not confirm:
        rprint("[red]⚠ This will delete ALL data. Use --confirm to proceed.[/red]")
        raise typer.Abort()

    asyncio.run(_db_reset())


async def _db_reset():
    """Reset database (async)."""
    rprint("[yellow]Resetting database...[/yellow]")
    await reset_db()
    rprint("[green]✓ Database reset complete[/green]")


# ============================================================================
# Keyword Commands
# ============================================================================


keywords_app = typer.Typer(help="Keyword management commands")
app.add_typer(keywords_app, name="keywords")


@keywords_app.command("add")
def keywords_add(
    kw: List[str] = typer.Option(..., "--kw", help="Keywords to add (can specify multiple)"),
):
    """Add keywords."""
    asyncio.run(_keywords_add(kw))


async def _keywords_add(keywords: List[str]):
    """Add keywords (async)."""
    async with get_session() as session:
        added = 0
        for keyword in keywords:
            # Check if exists
            result = await session.execute(
                select(Keyword).where(Keyword.keyword == keyword)
            )
            existing = result.scalar_one_or_none()

            if existing:
                rprint(f"[yellow]  Keyword '{keyword}' already exists[/yellow]")
            else:
                kw_obj = Keyword(keyword=keyword, added_by="user")
                session.add(kw_obj)
                added += 1
                rprint(f"[green]✓ Added keyword: {keyword}[/green]")

        await session.commit()

    rprint(f"\n[bold]Added {added} new keywords[/bold]")


@keywords_app.command("list")
def keywords_list():
    """List all keywords."""
    asyncio.run(_keywords_list())


async def _keywords_list():
    """List keywords (async)."""
    async with get_session() as session:
        result = await session.execute(select(Keyword).order_by(Keyword.created_at.desc()))
        keywords = result.scalars().all()

        if not keywords:
            rprint("[yellow]No keywords found[/yellow]")
            return

        table = Table(title="Keywords")
        table.add_column("ID", style="cyan")
        table.add_column("Keyword", style="green")
        table.add_column("Added By", style="yellow")
        table.add_column("Created At")

        for kw in keywords:
            table.add_row(
                str(kw.id),
                kw.keyword,
                kw.added_by or "unknown",
                kw.created_at.strftime("%Y-%m-%d %H:%M"),
            )

        console.print(table)


@keywords_app.command("remove")
def keywords_remove(
    kw: str = typer.Option(..., "--kw", help="Keyword to remove"),
):
    """Remove a keyword."""
    asyncio.run(_keywords_remove(kw))


async def _keywords_remove(keyword: str):
    """Remove keyword (async)."""
    async with get_session() as session:
        result = await session.execute(select(Keyword).where(Keyword.keyword == keyword))
        kw_obj = result.scalar_one_or_none()

        if not kw_obj:
            rprint(f"[red]Keyword '{keyword}' not found[/red]")
            return

        await session.delete(kw_obj)
        await session.commit()

    rprint(f"[green]✓ Removed keyword: {keyword}[/green]")


# ============================================================================
# Ingest Commands
# ============================================================================


@app.command("ingest")
def ingest(
    source: str = typer.Option(..., "--source", help="Source to ingest from"),
    kw: List[str] = typer.Option(..., "--kw", help="Keywords to search"),
    since: str = typer.Option("14d", "--since", help="Start time (e.g., '14d', '2024-01-01')"),
    until: str = typer.Option("now", "--until", help="End time"),
    limit: int = typer.Option(100, "--limit", help="Max items to fetch"),
):
    """Ingest data from a source."""
    asyncio.run(_ingest(source, kw, since, until, limit))


async def _ingest(
    source: str,
    keywords: List[str],
    since: str,
    until: str,
    limit: int,
):
    """Ingest data (async)."""
    # Parse time window
    since_dt, until_dt = parse_since_until(since, until)

    rprint(f"\n[bold cyan]Starting ingestion from {source}[/bold cyan]")
    rprint(f"Keywords: {', '.join(keywords)}")
    rprint(f"Time window: {since_dt} to {until_dt}")
    rprint(f"Limit: {limit}\n")

    # Get provider
    provider = _get_provider(source)

    if not await provider.is_available():
        rprint(f"[red]✗ Provider '{source}' is not available (check credentials)[/red]")
        return

    # Create ingestion record
    async with get_session() as session:
        ingestion = Ingestion(
            source=source,
            keyword=", ".join(keywords),
            since=since_dt,
            until=until_dt,
            status="running",
        )
        session.add(ingestion)
        await session.commit()
        ingestion_id = ingestion.id

    # Fetch items
    fetched = 0
    try:
        async with get_session() as session:
            async for item_data in provider.fetch(
                keywords, since=since_dt, until=until_dt, limit=limit
            ):
                # Create item
                item = Item(**item_data.to_dict())
                session.add(item)
                fetched += 1

                if fetched % 10 == 0:
                    await session.commit()
                    rprint(f"[green]  Fetched {fetched} items...[/green]")

            await session.commit()

        # Update ingestion record
        async with get_session() as session:
            result = await session.execute(select(Ingestion).where(Ingestion.id == ingestion_id))
            ingestion = result.scalar_one()
            ingestion.status = "completed"
            ingestion.fetched_count = fetched
            await session.commit()

        rprint(f"\n[bold green]✓ Ingestion complete: {fetched} items fetched[/bold green]")

    except Exception as e:
        logger.error(f"Ingestion error: {e}")
        async with get_session() as session:
            result = await session.execute(select(Ingestion).where(Ingestion.id == ingestion_id))
            ingestion = result.scalar_one()
            ingestion.status = "failed"
            ingestion.error = str(e)
            await session.commit()

        rprint(f"[red]✗ Ingestion failed: {e}[/red]")

    finally:
        await provider.close()


def _get_provider(source: str) -> Provider:
    """Get provider by name."""
    providers = {
        "reddit": RedditAPIProvider,
        "producthunt": ProductHuntProvider,
        "gtrends": GoogleTrendsProvider,
        "stackoverflow": StackOverflowProvider,
        "github": GitHubIssuesProvider,
    }

    provider_class = providers.get(source.lower())
    if not provider_class:
        raise ValueError(f"Unknown source: {source}")

    return provider_class()


# ============================================================================
# Analysis Commands
# ============================================================================


@app.command("analyze")
def analyze(
    window: str = typer.Option("14d", "--window", help="Analysis window (e.g., '7d', '30d')"),
    top: int = typer.Option(10, "--top", help="Top N opportunities to show"),
    out: Optional[str] = typer.Option(None, "--out", help="Output file (CSV)"),
):
    """Analyze opportunities."""
    asyncio.run(_analyze(window, top, out))


async def _analyze(window: str, top: int, out_path: Optional[str]):
    """Analyze opportunities (async)."""
    rprint(f"\n[bold cyan]Analyzing opportunities (window: {window})[/bold cyan]\n")

    # Parse window
    since_dt, until_dt = parse_time_window(window)
    window_days = (until_dt - since_dt).days

    # First, process NLP signals for items without signals
    async with get_session() as session:
        # Get items without signals
        result = await session.execute(
            select(Item)
            .outerjoin(Signal, Item.id == Signal.item_id)
            .where(Signal.id.is_(None))
        )
        items_without_signals = result.scalars().all()

        if items_without_signals:
            rprint(f"[yellow]Processing {len(items_without_signals)} items without signals...[/yellow]")
            for i, item in enumerate(items_without_signals):
                await process_item_signals(session, item)
                if (i + 1) % 10 == 0:
                    rprint(f"  Processed {i + 1}/{len(items_without_signals)}...")
            await session.commit()
            rprint("[green]✓ Signal processing complete[/green]\n")

    # Calculate opportunity scores
    scorer = OpportunityScorer(window_days=window_days)

    # Get all keywords
    async with get_session() as session:
        result = await session.execute(select(Keyword))
        keywords = result.scalars().all()

        if not keywords:
            rprint("[yellow]No keywords found. Add keywords with 'radar keywords add'[/yellow]")
            return

        rprint(f"Scoring {len(keywords)} keywords...\n")

        opportunities = []
        for kw in keywords:
            score_data = await scorer.score_topic(session, keyword=kw.keyword)
            if score_data["score"] > 0:
                opportunities.append(
                    {
                        "rank": 0,
                        "topic_keyword": kw.keyword,
                        "score": score_data["score"],
                        "volume": score_data["volume"],
                        "growth": score_data["growth"],
                        "engagement": score_data["engagement"],
                        "complaint_ratio": score_data["complaint_ratio"],
                        "examples": [],  # TODO: fetch example URLs
                    }
                )

    # Sort by score
    opportunities.sort(key=lambda x: x["score"], reverse=True)
    for i, opp in enumerate(opportunities, 1):
        opp["rank"] = i

    # Display results
    if not opportunities:
        rprint("[yellow]No opportunities found[/yellow]")
        return

    table = Table(title="Top Opportunities")
    table.add_column("Rank", style="cyan", justify="right")
    table.add_column("Keyword", style="green")
    table.add_column("Score", justify="right", style="bold magenta")
    table.add_column("Volume", justify="right")
    table.add_column("Growth", justify="right")
    table.add_column("Engagement", justify="right")
    table.add_column("Complaints", justify="right")

    for opp in opportunities[:top]:
        table.add_row(
            str(opp["rank"]),
            opp["topic_keyword"],
            f"{opp['score']:.1f}",
            str(opp["volume"]),
            f"{opp['growth']:.2f}x",
            f"{opp['engagement']:.2f}",
            f"{opp['complaint_ratio'] * 100:.1f}%",
        )

    console.print(table)

    # Export if requested
    if out_path:
        export_to_csv(opportunities, Path(out_path))
        rprint(f"\n[green]✓ Exported to {out_path}[/green]")


# ============================================================================
# Export Commands
# ============================================================================


@app.command("export")
def export_cmd(
    fmt: str = typer.Option("csv", "--fmt", help="Format: csv, json, md"),
    path: str = typer.Option("out/report", "--path", help="Output file path (without extension)"),
):
    """Export analysis results."""
    asyncio.run(_export(fmt, path))


async def _export(fmt: str, path_str: str):
    """Export results (async)."""
    # For now, re-run analysis and export
    # In production, would cache results
    rprint(f"[yellow]Re-running analysis for export...[/yellow]")

    scorer = OpportunityScorer(window_days=14)

    async with get_session() as session:
        result = await session.execute(select(Keyword))
        keywords = result.scalars().all()

        opportunities = []
        for kw in keywords:
            score_data = await scorer.score_topic(session, keyword=kw.keyword)
            if score_data["score"] > 0:
                opportunities.append(
                    {
                        "rank": 0,
                        "topic_keyword": kw.keyword,
                        "score": score_data["score"],
                        "volume": score_data["volume"],
                        "growth": score_data["growth"],
                        "engagement": score_data["engagement"],
                        "complaint_ratio": score_data["complaint_ratio"],
                        "examples": [],
                    }
                )

    opportunities.sort(key=lambda x: x["score"], reverse=True)
    for i, opp in enumerate(opportunities, 1):
        opp["rank"] = i

    # Export
    if fmt == "csv":
        output_path = Path(f"{path_str}.csv")
        export_to_csv(opportunities, output_path)
    elif fmt == "json":
        output_path = Path(f"{path_str}.json")
        export_to_json(opportunities, output_path)
    elif fmt == "md":
        output_path = Path(f"{path_str}.md")
        export_to_markdown(opportunities, output_path)
    else:
        rprint(f"[red]Unknown format: {fmt}[/red]")
        return

    rprint(f"[green]✓ Exported to {output_path}[/green]")


# ============================================================================
# Interactive Run Command
# ============================================================================


@app.command("run")
def run_interactive():
    """Run interactive radar scan."""
    asyncio.run(_run_interactive())


async def _run_interactive():
    """Run interactive scan (async)."""
    rprint("\n[bold cyan]═══ RADAR DE NECESIDADES ═══[/bold cyan]\n")

    # Step 1: Keywords or Hits?
    choice = typer.prompt(
        "¿Ingresar palabras clave o generar sugerencias ('hits')? [ingresar/generar]",
        default="generar",
    )

    keywords = []

    if choice.lower().startswith("i"):
        # Manual keywords
        kw_input = typer.prompt("Palabras clave (separadas por coma)")
        keywords = [k.strip() for k in kw_input.split(",") if k.strip()]

    else:
        # Generate hits
        rprint("\n[yellow]Generando sugerencias...[/yellow]")

        async with get_session() as session:
            hits = await generate_hits(session, window_days=30, top_n=15)

        if not hits:
            rprint("[red]No se pudieron generar sugerencias. Ingresa keywords manualmente.[/red]")
            kw_input = typer.prompt("Palabras clave (separadas por coma)")
            keywords = [k.strip() for k in kw_input.split(",") if k.strip()]
        else:
            rprint(format_hits_for_display(hits))

            selection = typer.prompt(
                "\nSelecciona hits (números separados por coma, ej: 1,3,5) o presiona Enter para todos",
                default="",
            )

            if selection.strip():
                indices = [int(i.strip()) - 1 for i in selection.split(",") if i.strip().isdigit()]
                keywords = [hits[i]["keyword"] for i in indices if 0 <= i < len(hits)]
            else:
                keywords = [hit["keyword"] for hit in hits[:10]]

    if not keywords:
        rprint("[red]No keywords selected. Exiting.[/red]")
        return

    # Add keywords to database
    async with get_session() as session:
        for kw in keywords:
            result = await session.execute(select(Keyword).where(Keyword.keyword == kw))
            existing = result.scalar_one_or_none()
            if not existing:
                session.add(Keyword(keyword=kw, added_by="auto"))
        await session.commit()

    rprint(f"\n[green]Usando keywords: {', '.join(keywords)}[/green]\n")

    # Step 2: Time window
    since = typer.prompt("Ventana temporal (ej: 7d, 14d, 30d)", default="14d")

    # Step 3: Sources
    rprint("\nFuentes disponibles:")
    rprint("1. Reddit")
    rprint("2. Product Hunt")
    rprint("3. Google Trends")
    rprint("4. StackOverflow")
    rprint("5. GitHub Issues")

    sources_input = typer.prompt(
        "Fuentes a usar (números separados por coma, ej: 1,2,3)",
        default="1,2,3",
    )

    source_map = {
        "1": "reddit",
        "2": "producthunt",
        "3": "gtrends",
        "4": "stackoverflow",
        "5": "github",
    }

    sources = [
        source_map[s.strip()]
        for s in sources_input.split(",")
        if s.strip() in source_map
    ]

    if not sources:
        rprint("[yellow]No sources selected. Using default: reddit, gtrends[/yellow]")
        sources = ["reddit", "gtrends"]

    # Step 4: Run ingestion
    rprint(f"\n[bold]Ejecutando ingesta desde {len(sources)} fuentes...[/bold]\n")

    for source in sources:
        try:
            await _ingest(source, keywords, since, "now", limit=100)
        except Exception as e:
            rprint(f"[red]Error ingesting from {source}: {e}[/red]")

    # Step 5: Analyze
    rprint("\n[bold]Analizando oportunidades...[/bold]\n")
    await _analyze(since, top=10, out_path=None)

    # Step 6: Export?
    export_choice = typer.prompt(
        "\n¿Exportar resultados? [csv/json/md/no]",
        default="no",
    )

    if export_choice.lower() in ["csv", "json", "md"]:
        settings = get_settings()
        output_path = settings.output_dir / f"radar_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        await _export(export_choice, str(output_path))

    rprint("\n[bold green]✓ Radar scan complete![/bold green]\n")


# ============================================================================
# Main Entry Point
# ============================================================================


if __name__ == "__main__":
    app()
