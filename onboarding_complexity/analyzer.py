"""Core analysis engine for complexity assessment."""

from datetime import datetime
from pathlib import Path
from typing import Dict, Any
from dataclasses import dataclass, asdict

from .metrics import (
    calculate_language_diversity,
    calculate_architecture_complexity,
    calculate_documentation_gap,
    calculate_dependency_complexity,
    calculate_knowledge_concentration,
    calculate_codebase_size,
)


@dataclass
class ComplexityResult:
    """Analysis result for a repository."""

    repository_path: str
    analysis_date: str
    language_diversity: Dict[str, Any]
    architecture_complexity: Dict[str, Any]
    documentation_gap: Dict[str, Any]
    dependency_complexity: Dict[str, Any]
    knowledge_concentration: Dict[str, Any]
    codebase_size: Dict[str, Any]
    overall_score: float
    onboarding_estimates: Dict[str, str]
    recommendations: list

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return asdict(self)


class ComplexityAnalyzer:
    """Analyze repository complexity for onboarding time estimation."""

    def __init__(self, repo_path: str):
        """Initialize analyzer with repository path."""
        self.repo_path = Path(repo_path).resolve()
        if not self.repo_path.exists():
            raise ValueError(f"Repository path does not exist: {repo_path}")

    def analyze(self) -> ComplexityResult:
        """Run analysis and return results."""
        # Calculate all metrics
        lang_score, lang_data = calculate_language_diversity(str(self.repo_path))
        arch_score, arch_data = calculate_architecture_complexity(str(self.repo_path))
        doc_score, doc_data = calculate_documentation_gap(str(self.repo_path))
        dep_score, dep_data = calculate_dependency_complexity(str(self.repo_path))
        know_score, know_data = calculate_knowledge_concentration(str(self.repo_path))
        size_score, size_data = calculate_codebase_size(str(self.repo_path))

        # Calculate overall score (weighted average)
        weights = {
            'language': 0.15,
            'architecture': 0.20,
            'documentation': 0.20,
            'dependency': 0.15,
            'knowledge': 0.15,
            'size': 0.15,
        }

        overall_score = (
            lang_score * weights['language'] +
            arch_score * weights['architecture'] +
            doc_score * weights['documentation'] +
            dep_score * weights['dependency'] +
            know_score * weights['knowledge'] +
            size_score * weights['size']
        )

        # Generate onboarding time estimates
        onboarding_estimates = self._calculate_onboarding_time(overall_score)

        # Generate recommendations
        recommendations = self._generate_recommendations(
            lang_score, arch_score, doc_score, dep_score, know_score, size_score,
            lang_data, arch_data, doc_data, dep_data, know_data, size_data
        )

        return ComplexityResult(
            repository_path=str(self.repo_path),
            analysis_date=datetime.now().strftime('%Y-%m-%d'),
            language_diversity={
                'score': round(lang_score, 1),
                'languages': lang_data,
            },
            architecture_complexity={
                'score': round(arch_score, 1),
                'details': arch_data,
            },
            documentation_gap={
                'score': round(doc_score, 1),
                'details': doc_data,
            },
            dependency_complexity={
                'score': round(dep_score, 1),
                'details': dep_data,
            },
            knowledge_concentration={
                'score': round(know_score, 1),
                'details': know_data,
            },
            codebase_size={
                'score': round(size_score, 1),
                'details': size_data,
            },
            overall_score=round(overall_score, 1),
            onboarding_estimates=onboarding_estimates,
            recommendations=recommendations,
        )

    def _calculate_onboarding_time(self, overall_score: float) -> Dict[str, str]:
        """Calculate onboarding time estimates for different experience levels."""
        # Base weeks multipliers based on overall complexity
        if overall_score < 2:
            base_weeks = 1
        elif overall_score < 4:
            base_weeks = 2
        elif overall_score < 6:
            base_weeks = 4
        elif overall_score < 8:
            base_weeks = 7
        else:
            base_weeks = 12

        # Adjustments for experience levels
        junior_weeks = base_weeks * 1.75
        mid_weeks = base_weeks
        senior_weeks = base_weeks * 0.5

        def format_estimate(weeks: float) -> str:
            """Format week estimate as range."""
            low = int(weeks * 0.8)
            high = int(weeks * 1.2)
            if low == high:
                return f"{low} weeks"
            return f"{low}-{high} weeks"

        return {
            'junior': format_estimate(junior_weeks),
            'mid': format_estimate(mid_weeks),
            'senior': format_estimate(senior_weeks),
        }

    def _generate_recommendations(
        self,
        lang_score: float,
        arch_score: float,
        doc_score: float,
        dep_score: float,
        know_score: float,
        size_score: float,
        lang_data: Dict,
        arch_data: Dict,
        doc_data: Dict,
        dep_data: Dict,
        know_data: Dict,
        size_data: Dict,
    ) -> list:
        """Generate actionable recommendations based on scores."""
        recommendations = []

        # Language diversity recommendations
        if len(lang_data) > 4:
            recommendations.append(
                "Reduce language diversity (5+ languages) - standardize on 2-3 core languages"
            )

        # Architecture recommendations
        if arch_data.get('max_depth', 0) > 7:
            recommendations.append(
                "Simplify directory structure - current depth exceeds best practices (>7)"
            )

        if arch_data.get('service_count', 0) > 8:
            recommendations.append(
                "Document microservice architecture - 8+ services require clear documentation"
            )

        # Documentation recommendations
        if doc_score > 6:
            recommendations.append(
                "Create ARCHITECTURE.md documenting system design and key concepts"
            )

        if not doc_data.get('has_contributing', False):
            recommendations.append(
                "Add CONTRIBUTING.md with setup instructions and development workflow"
            )

        if doc_data.get('comment_ratio', 0) < 0.15:
            recommendations.append(
                "Increase inline code comments - critical functions should explain intent"
            )

        # Dependency recommendations
        if dep_data.get('total_dependencies', 0) > 200:
            recommendations.append(
                "Audit and reduce dependencies - consider consolidating similar packages"
            )

        # Knowledge concentration recommendations
        if know_data.get('bus_factor', 1) < 2:
            recommendations.append(
                "Improve knowledge distribution - key systems dependent on few contributors"
            )

        # Size recommendations
        if size_data.get('total_lines', 0) > 100000:
            recommendations.append(
                "Break into smaller modules - >100K LOC monolith difficult to navigate"
            )

        if not recommendations:
            recommendations.append(
                "Codebase is well-structured! Maintain current practices and documentation."
            )

        return recommendations
