"""Unit tests for analyzer module."""

import os
import tempfile
from pathlib import Path

import pytest

from onboarding_complexity.analyzer import ComplexityAnalyzer
from onboarding_complexity.metrics import (
    calculate_language_diversity,
    calculate_architecture_complexity,
    calculate_documentation_gap,
    calculate_dependency_complexity,
    calculate_knowledge_concentration,
    calculate_codebase_size,
)


@pytest.fixture
def temp_repo():
    """Create a temporary repository for testing."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield tmpdir


class TestLanguageDiversity:
    """Test language diversity metric calculation."""

    def test_single_language(self, temp_repo):
        """Test detection of single language."""
        # Create Python files
        Path(temp_repo, "script1.py").write_text("print('hello')")
        Path(temp_repo, "script2.py").write_text("print('world')")

        score, langs = calculate_language_diversity(temp_repo)
        assert score <= 3.0
        assert 'Python' in langs
        assert len(langs) == 1

    def test_multiple_languages(self, temp_repo):
        """Test detection of multiple languages."""
        Path(temp_repo, "script.py").write_text("print('hello')")
        Path(temp_repo, "script.js").write_text("console.log('hello')")
        Path(temp_repo, "script.go").write_text("fmt.Println('hello')")

        score, langs = calculate_language_diversity(temp_repo)
        assert score > 3.0
        assert len(langs) >= 2

    def test_ignores_hidden_dirs(self, temp_repo):
        """Test that hidden directories are ignored."""
        Path(temp_repo, ".hidden").mkdir()
        Path(temp_repo, ".hidden", "script.py").write_text("print('hidden')")
        Path(temp_repo, "script.js").write_text("console.log('visible')")

        score, langs = calculate_language_diversity(temp_repo)
        # Should only detect JavaScript
        assert 'JavaScript' in langs
        assert 'Python' not in langs or len(langs) == 1


class TestArchitectureComplexity:
    """Test architecture complexity metric calculation."""

    def test_shallow_structure(self, temp_repo):
        """Test detection of shallow directory structure."""
        Path(temp_repo, "file1.py").write_text("pass")
        Path(temp_repo, "file2.py").write_text("pass")

        score, details = calculate_architecture_complexity(temp_repo)
        assert details['max_depth'] <= 1
        assert score < 5.0

    def test_deep_structure(self, temp_repo):
        """Test detection of deep directory structure."""
        deep_path = Path(temp_repo, "a", "b", "c", "d", "e", "f", "g")
        deep_path.mkdir(parents=True)
        (deep_path / "file.py").write_text("pass")

        score, details = calculate_architecture_complexity(temp_repo)
        assert details['max_depth'] > 5
        assert score > 3.0

    def test_microservice_detection(self, temp_repo):
        """Test detection of microservices structure."""
        services_dir = Path(temp_repo, "services")
        services_dir.mkdir()
        (services_dir / "auth").mkdir()
        (services_dir / "api").mkdir()
        (services_dir / "worker").mkdir()

        score, details = calculate_architecture_complexity(temp_repo)
        assert details['service_count'] >= 2


class TestDocumentationGap:
    """Test documentation gap metric calculation."""

    def test_no_documentation(self, temp_repo):
        """Test detection of missing documentation."""
        Path(temp_repo, "script.py").write_text("pass")

        score, details = calculate_documentation_gap(temp_repo)
        assert score > 5.0
        assert not details['has_readme']

    def test_has_readme(self, temp_repo):
        """Test detection of README file."""
        Path(temp_repo, "README.md").write_text("# Project")

        score, details = calculate_documentation_gap(temp_repo)
        assert details['has_readme']
        assert score < 8.0

    def test_has_contributing(self, temp_repo):
        """Test detection of CONTRIBUTING file."""
        Path(temp_repo, "CONTRIBUTING.md").write_text("# Contributing")

        score, details = calculate_documentation_gap(temp_repo)
        assert details['has_contributing']


class TestDependencyComplexity:
    """Test dependency complexity metric calculation."""

    def test_no_dependencies(self, temp_repo):
        """Test detection when no dependencies exist."""
        Path(temp_repo, "script.py").write_text("pass")

        score, details = calculate_dependency_complexity(temp_repo)
        assert details['total_dependencies'] == 0
        assert score <= 2.0

    def test_python_dependencies(self, temp_repo):
        """Test detection of Python dependencies."""
        requirements = """
requests==2.28.0
django==4.1.0
celery==5.2.0
        """
        Path(temp_repo, "requirements.txt").write_text(requirements)

        score, details = calculate_dependency_complexity(temp_repo)
        assert details['total_dependencies'] >= 1


class TestKnowledgeConcentration:
    """Test knowledge concentration metric calculation."""

    def test_default_bus_factor(self, temp_repo):
        """Test bus factor calculation without git."""
        Path(temp_repo, "file.py").write_text("pass")

        score, details = calculate_knowledge_concentration(temp_repo)
        # Should have default values
        assert 'bus_factor' in details
        assert details['bus_factor'] >= 1


class TestCodebaseSize:
    """Test codebase size metric calculation."""

    def test_small_codebase(self, temp_repo):
        """Test detection of small codebase."""
        Path(temp_repo, "file1.py").write_text("pass")
        Path(temp_repo, "file2.py").write_text("pass")

        score, details = calculate_codebase_size(temp_repo)
        assert details['total_files'] == 2
        assert score < 3.0

    def test_large_codebase(self, temp_repo):
        """Test detection of large codebase."""
        # Create many files
        for i in range(50):
            Path(temp_repo, f"file{i}.py").write_text("x = 1\n" * 500)

        score, details = calculate_codebase_size(temp_repo)
        assert details['total_files'] >= 50
        assert details['total_lines'] > 10000


class TestComplexityAnalyzer:
    """Test main analyzer class."""

    def test_analyze_simple_repo(self, temp_repo):
        """Test analysis of simple repository."""
        Path(temp_repo, "README.md").write_text("# Project")
        Path(temp_repo, "main.py").write_text("def hello(): pass")

        analyzer = ComplexityAnalyzer(temp_repo)
        result = analyzer.analyze()

        assert result.overall_score >= 0
        assert result.overall_score <= 10
        assert 'junior' in result.onboarding_estimates
        assert 'mid' in result.onboarding_estimates
        assert 'senior' in result.onboarding_estimates
        assert len(result.recommendations) > 0

    def test_analyze_invalid_path(self):
        """Test analysis with invalid path."""
        with pytest.raises(ValueError):
            ComplexityAnalyzer("/nonexistent/path")

    def test_result_to_dict(self, temp_repo):
        """Test result serialization."""
        Path(temp_repo, "file.py").write_text("pass")

        analyzer = ComplexityAnalyzer(temp_repo)
        result = analyzer.analyze()
        result_dict = result.to_dict()

        assert isinstance(result_dict, dict)
        assert 'overall_score' in result_dict
        assert 'onboarding_estimates' in result_dict
        assert 'recommendations' in result_dict
