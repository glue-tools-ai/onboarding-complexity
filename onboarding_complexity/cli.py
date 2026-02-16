"""Command-line interface for onboarding complexity analysis."""

import json
import sys
from pathlib import Path
from typing import Optional

import click
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text

from .analyzer import ComplexityAnalyzer


console = Console()


def get_complexity_color(score: float) -> str:
    """Get color for complexity score."""
    if score < 2:
        return "green"
    elif score < 4:
        return "blue"
    elif score < 6:
        return "yellow"
    elif score < 8:
        return "orange1"
    else:
        return "red"


def get_complexity_label(score: float) -> str:
    """Get label for complexity score."""
    if score < 2:
        return "Very Simple"
    elif score < 4:
        return "Simple"
    elif score < 6:
        return "Moderate"
    elif score < 8:
        return "Complex"
    else:
        return "Very Complex"


@click.group()
@click.version_option()
def main():
    """Estimate developer onboarding time from repository structure."""
    pass


@main.command()
@click.argument('path', type=click.Path(exists=True), default='.')
@click.option('--format', type=click.Choice(['table', 'json', 'markdown']),
              default='table', help='Output format')
@click.option('--experience-level', type=click.Choice(['junior', 'mid', 'senior']),
              default='mid', help='Developer experience level')
def analyze(path: str, format: str, experience_level: str):
    """Analyze repository and estimate onboarding time."""
    try:
        analyzer = ComplexityAnalyzer(path)
        result = analyzer.analyze()

        if format == 'json':
            output_json(result)
        elif format == 'markdown':
            output_markdown(result, experience_level)
        else:
            output_table(result, experience_level)

    except ValueError as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(1)
    except Exception as e:
        console.print(f"[red]Unexpected error: {e}[/red]")
        sys.exit(1)


@main.command()
@click.argument('path1', type=click.Path(exists=True))
@click.argument('path2', type=click.Path(exists=True))
@click.option('--format', type=click.Choice(['table', 'json', 'markdown']),
              default='table', help='Output format')
def compare(path1: str, path2: str, format: str):
    """Compare complexity of two repositories."""
    try:
        analyzer1 = ComplexityAnalyzer(path1)
        analyzer2 = ComplexityAnalyzer(path2)

        result1 = analyzer1.analyze()
        result2 = analyzer2.analyze()

        if format == 'json':
            output_comparison_json(result1, result2)
        elif format == 'markdown':
            output_comparison_markdown(result1, result2)
        else:
            output_comparison_table(result1, result2)

    except ValueError as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(1)
    except Exception as e:
        console.print(f"[red]Unexpected error: {e}[/red]")
        sys.exit(1)


def output_table(result, experience_level: str):
    """Output analysis in table format."""
    console.print()
    console.print("[bold blue]📊 Onboarding Complexity Analysis[/bold blue]")
    console.print()

    # Repository info
    repo_name = Path(result.repository_path).name
    console.print(f"[bold]Repository:[/bold] {repo_name}")
    console.print(f"[bold]Analysis Date:[/bold] {result.analysis_date}")
    console.print()

    # Metrics table
    console.print("[bold]━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━[/bold]")
    console.print("[bold]METRICS[/bold]")
    console.print("[bold]━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━[/bold]")

    metrics_table = Table(show_header=False, box=None, padding=(0, 2))

    metrics = [
        ("Language Diversity", result.language_diversity['score'],
         f"({len(result.language_diversity['languages'])} languages)"),
        ("Architecture Complexity", result.architecture_complexity['score'],
         f"(depth: {result.architecture_complexity['details']['max_depth']}, "
         f"services: {result.architecture_complexity['details']['service_count']})"),
        ("Documentation Gap", result.documentation_gap['score'],
         f"(README: {'yes' if result.documentation_gap['details'].get('has_readme') else 'no'})"),
        ("Dependency Complexity", result.dependency_complexity['score'],
         f"({result.dependency_complexity['details']['total_dependencies']} total deps)"),
        ("Knowledge Concentration", result.knowledge_concentration['score'],
         f"(bus factor: {result.knowledge_concentration['details']['bus_factor']})"),
        ("Codebase Size", result.codebase_size['score'],
         f"({result.codebase_size['details']['total_files']} files, "
         f"{result.codebase_size['details']['total_lines']}K LOC)"),
    ]

    for label, score, detail in metrics:
        color = get_complexity_color(score)
        metrics_table.add_row(
            label,
            f"[{color}]{score}/10[/{color}]",
            detail
        )

    console.print(metrics_table)
    console.print()

    # Overall score
    console.print("[bold]━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━[/bold]")
    console.print("[bold]COMPLEXITY RATING[/bold]")
    console.print("[bold]━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━[/bold]")

    overall_color = get_complexity_color(result.overall_score)
    complexity_label = get_complexity_label(result.overall_score)

    complexity_text = Text()
    complexity_text.append(f"Overall Score: ", style="bold")
    complexity_text.append(f"{result.overall_score}/10", style=f"{overall_color} bold")
    complexity_text.append(f" ({complexity_label})", style="bold")

    console.print(complexity_text)
    console.print()

    # Onboarding estimates
    console.print("[bold]━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━[/bold]")
    console.print("[bold]ONBOARDING TIME ESTIMATE[/bold]")
    console.print("[bold]━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━[/bold]")

    estimates_table = Table(show_header=False, box=None, padding=(0, 2))

    for level, estimate in [
        ("Junior Developer", result.onboarding_estimates['junior']),
        ("Mid-level Developer", result.onboarding_estimates['mid']),
        ("Senior Developer", result.onboarding_estimates['senior']),
    ]:
        highlight = " ← " if level.lower().replace('-level', '').replace(' developer', '') == experience_level else ""
        estimates_table.add_row(level, estimate + highlight)

    console.print(estimates_table)
    console.print()

    # Recommendations
    console.print("[bold]━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━[/bold]")
    console.print("[bold]RECOMMENDATIONS[/bold]")
    console.print("[bold]━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━[/bold]")

    for i, rec in enumerate(result.recommendations[:5], 1):
        console.print(f"  {i}. {rec}")

    console.print()


def output_json(result):
    """Output analysis in JSON format."""
    data = result.to_dict()
    console.print(json.dumps(data, indent=2))


def output_markdown(result, experience_level: str):
    """Output analysis in Markdown format."""
    repo_name = Path(result.repository_path).name
    recs = "\n".join(f"- {rec}" for rec in result.recommendations[:5])
    output = f"""# Onboarding Complexity Report: {repo_name}

**Analysis Date:** {result.analysis_date}

## Summary
| Metric | Score | Details |
|--------|-------|---------|
| Language Diversity | {result.language_diversity['score']}/10 | {len(result.language_diversity['languages'])} languages |
| Architecture Complexity | {result.architecture_complexity['score']}/10 | Depth: {result.architecture_complexity['details']['max_depth']}, Services: {result.architecture_complexity['details']['service_count']} |
| Documentation Gap | {result.documentation_gap['score']}/10 | README: {result.documentation_gap['details'].get('has_readme', False)} |
| Dependency Complexity | {result.dependency_complexity['score']}/10 | {result.dependency_complexity['details']['total_dependencies']} deps |
| Knowledge Concentration | {result.knowledge_concentration['score']}/10 | Bus Factor: {result.knowledge_concentration['details']['bus_factor']} |
| Codebase Size | {result.codebase_size['score']}/10 | {result.codebase_size['details']['total_files']} files, {result.codebase_size['details']['total_lines']}K LOC |

## Overall Complexity
**Score:** {result.overall_score}/10 ({get_complexity_label(result.overall_score)})

## Onboarding Estimates
- Junior: {result.onboarding_estimates['junior']}
- Mid-level: {result.onboarding_estimates['mid']}
- Senior: {result.onboarding_estimates['senior']}

## Recommendations
{recs}"""
    console.print(output)


def output_comparison_table(result1, result2):
    """Output comparison in table format."""
    console.print()
    console.print("[bold blue]📊 Repository Comparison[/bold blue]")
    console.print()

    repo1_name = Path(result1.repository_path).name
    repo2_name = Path(result2.repository_path).name

    # Comparison table
    console.print("[bold]━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━[/bold]")
    console.print("[bold]METRICS COMPARISON[/bold]")
    console.print("[bold]━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━[/bold]")

    comp_table = Table(show_header=True, box=None, padding=(0, 2))
    comp_table.add_column("Metric", style="bold")
    comp_table.add_column(repo1_name)
    comp_table.add_column(repo2_name)

    metrics_data = [
        ("Language Diversity", result1.language_diversity['score'],
         result2.language_diversity['score']),
        ("Architecture Complexity", result1.architecture_complexity['score'],
         result2.architecture_complexity['score']),
        ("Documentation Gap", result1.documentation_gap['score'],
         result2.documentation_gap['score']),
        ("Dependency Complexity", result1.dependency_complexity['score'],
         result2.dependency_complexity['score']),
        ("Knowledge Concentration", result1.knowledge_concentration['score'],
         result2.knowledge_concentration['score']),
        ("Codebase Size", result1.codebase_size['score'],
         result2.codebase_size['score']),
        ("Overall Score", result1.overall_score, result2.overall_score),
    ]

    for label, score1, score2 in metrics_data:
        color1 = get_complexity_color(score1)
        color2 = get_complexity_color(score2)

        comp_table.add_row(
            label,
            f"[{color1}]{score1}/10[/{color1}]",
            f"[{color2}]{score2}/10[/{color2}]",
        )

    console.print(comp_table)
    console.print()


def output_comparison_json(result1, result2):
    """Output comparison in JSON format."""
    data = {
        'comparison': {
            result1.repository_path: result1.to_dict(),
            result2.repository_path: result2.to_dict(),
        }
    }
    console.print(json.dumps(data, indent=2))


def output_comparison_markdown(result1, result2):
    """Output comparison in Markdown format."""
    r1, r2 = Path(result1.repository_path).name, Path(result2.repository_path).name
    output = f"""# Repository Comparison: {r1} vs {r2}

| Metric | {r1} | {r2} |
|--------|---|---|
| Language Diversity | {result1.language_diversity['score']}/10 | {result2.language_diversity['score']}/10 |
| Architecture | {result1.architecture_complexity['score']}/10 | {result2.architecture_complexity['score']}/10 |
| Documentation | {result1.documentation_gap['score']}/10 | {result2.documentation_gap['score']}/10 |
| Dependencies | {result1.dependency_complexity['score']}/10 | {result2.dependency_complexity['score']}/10 |
| Knowledge | {result1.knowledge_concentration['score']}/10 | {result2.knowledge_concentration['score']}/10 |
| Codebase Size | {result1.codebase_size['score']}/10 | {result2.codebase_size['score']}/10 |
| **Overall** | **{result1.overall_score}/10** | **{result2.overall_score}/10** |
"""
    console.print(output)


if __name__ == '__main__':
    main()
