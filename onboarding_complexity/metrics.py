"""Metric calculation functions for complexity analysis."""

import os
from collections import defaultdict
from pathlib import Path
from typing import Dict, List, Tuple


def calculate_language_diversity(root_path: str) -> Tuple[float, Dict[str, int]]:
    """Calculate language diversity score (0-10)."""
    LANGUAGE_EXTENSIONS = {
        '.py': 'Python',
        '.js': 'JavaScript',
        '.ts': 'TypeScript',
        '.jsx': 'JavaScript',
        '.tsx': 'TypeScript',
        '.java': 'Java',
        '.go': 'Go',
        '.rs': 'Rust',
        '.cpp': 'C++',
        '.c': 'C',
        '.h': 'C',
        '.hpp': 'C++',
        '.rb': 'Ruby',
        '.php': 'PHP',
        '.swift': 'Swift',
        '.kt': 'Kotlin',
        '.scala': 'Scala',
        '.r': 'R',
    }

    language_counts = defaultdict(int)
    skip_dirs = ['node_modules', 'venv', 'env', 'vendor', '.git']

    for root, _, files in os.walk(root_path):
        if any(part.startswith('.') or part in skip_dirs for part in Path(root).parts):
            continue
        for file in files:
            ext = Path(file).suffix.lower()
            if ext in LANGUAGE_EXTENSIONS:
                language_counts[LANGUAGE_EXTENSIONS[ext]] += 1

    if not language_counts:
        return 0.0, {}

    num_languages = len(language_counts)
    sorted_counts = sorted(language_counts.values(), reverse=True)

    # Score increases with language diversity
    if num_languages == 1:
        score = 1.0
    elif num_languages == 2:
        score = 3.0
    elif num_languages == 3:
        score = 5.0
    elif num_languages <= 5:
        score = 7.0
    else:
        score = 9.0

    # Adjust based on concentration
    if sorted_counts:
        primary_ratio = sorted_counts[0] / sum(sorted_counts)
        if primary_ratio > 0.9:
            score = min(score, 3.0)
        elif primary_ratio > 0.7:
            score = min(score, 5.0)

    return min(score, 10.0), dict(language_counts)


def calculate_architecture_complexity(root_path: str) -> Tuple[float, Dict[str, any]]:
    """Calculate architecture complexity score (0-10)."""
    max_depth = dir_count = file_count = 0
    skip_dirs = {'node_modules', 'venv', 'env', 'vendor', '__pycache__'}

    for root, dirs, files in os.walk(root_path):
        dirs[:] = [d for d in dirs if not d.startswith('.') and d not in skip_dirs]
        depth = len(Path(root).relative_to(root_path).parts)
        max_depth = max(max_depth, depth)
        dir_count += 1
        file_count += len(files)

    # Detect services (common patterns for microservices)
    services = 0
    service_patterns = ['services', 'microservices', 'apps', 'packages']
    for pattern in service_patterns:
        pattern_path = os.path.join(root_path, pattern)
        if os.path.isdir(pattern_path):
            services = len([d for d in os.listdir(pattern_path)
                           if os.path.isdir(os.path.join(pattern_path, d))
                           and not d.startswith('.')])
            break

    # Count config files
    config_files = 0
    for root, _, files in os.walk(root_path):
        config_patterns = ['config', 'settings', 'docker', 'kubernetes', 'helm']
        for f in files:
            if any(pattern in f.lower() for pattern in config_patterns):
                config_files += 1

    # Calculate score
    score = 1.0

    if max_depth > 6:
        score += 4.0
    elif max_depth > 4:
        score += 2.5
    elif max_depth > 2:
        score += 1.0

    if services > 5:
        score += 4.0
    elif services > 2:
        score += 2.0
    elif services > 0:
        score += 1.0

    if config_files > 10:
        score += 2.0
    elif config_files > 5:
        score += 1.0

    return min(score, 10.0), {
        'max_depth': max_depth,
        'service_count': services,
        'config_file_count': config_files,
        'directory_count': dir_count,
    }


def calculate_documentation_gap(root_path: str) -> Tuple[float, Dict[str, any]]:
    """Calculate documentation gap score (0-10)."""
    score = 8.0  # Start pessimistic
    details = {
        'has_readme': False,
        'has_contributing': False,
        'has_architecture': False,
        'has_api_docs': False,
        'comment_ratio': 0.0,
    }

    # Check for key documentation files
    doc_files = os.listdir(root_path)

    if any(f.lower().startswith('readme') for f in doc_files):
        details['has_readme'] = True
        score -= 3.0

    if any(f.lower() in ['contributing.md', 'contributing.rst'] for f in doc_files):
        details['has_contributing'] = True
        score -= 1.5

    if any(f.lower() in ['architecture.md', 'arch.md', 'design.md'] for f in doc_files):
        details['has_architecture'] = True
        score -= 1.5

    docs_dir = os.path.join(root_path, 'docs')
    if os.path.isdir(docs_dir) and os.listdir(docs_dir):
        details['has_api_docs'] = True
        score -= 2.0

    # Sample comments
    comment_count = total_lines = sample_size = 0
    source_ext = ('.py', '.js', '.ts', '.java', '.go', '.rs')

    for root, _, files in os.walk(root_path):
        if sample_size > 100 or any(part.startswith('.') for part in Path(root).parts):
            break
        for f in files:
            if sample_size > 100 or not f.endswith(source_ext):
                continue
            try:
                with open(os.path.join(root, f), 'r', encoding='utf-8', errors='ignore') as fp:
                    for line in fp:
                        total_lines += 1
                        if line.strip().startswith(('#', '//')):
                            comment_count += 1
                sample_size += 1
            except Exception:
                pass

    if total_lines > 0:
        ratio = min(comment_count / total_lines, 1.0)
        details['comment_ratio'] = ratio
        if ratio > 0.3:
            score -= 1.5
        elif ratio > 0.15:
            score -= 0.75

    return max(score, 1.0), details


def calculate_dependency_complexity(root_path: str) -> Tuple[float, Dict[str, any]]:
    """Calculate dependency complexity score (0-10)."""
    score = 1.0
    details = {
        'total_dependencies': 0,
        'internal_dependencies': 0,
        'framework_count': 0,
    }

    # Check Python dependencies
    requirements_files = [
        'requirements.txt',
        'Pipfile',
        'setup.py',
        'setup.cfg',
        'pyproject.toml',
    ]

    py_deps = 0
    for req_file in requirements_files:
        path = os.path.join(root_path, req_file)
        if os.path.exists(path):
            try:
                with open(path, 'r', encoding='utf-8') as f:
                    for line in f:
                        line = line.strip()
                        if line and not line.startswith('#') and '==' in line:
                            py_deps += 1
            except Exception:
                pass

    # Check Node.js dependencies
    package_json = os.path.join(root_path, 'package.json')
    js_deps = 0
    if os.path.exists(package_json):
        try:
            import json
            with open(package_json, 'r', encoding='utf-8') as f:
                pkg = json.load(f)
                js_deps = len(pkg.get('dependencies', {})) + \
                         len(pkg.get('devDependencies', {}))
        except Exception:
            pass

    # Check Java dependencies
    pom_xml = os.path.join(root_path, 'pom.xml')
    go_mod = os.path.join(root_path, 'go.mod')

    details['total_dependencies'] = py_deps + js_deps

    # Detect internal/monorepo packages
    workspace_dir = os.path.join(root_path, 'packages')
    if os.path.isdir(workspace_dir):
        details['internal_dependencies'] = len([d for d in os.listdir(workspace_dir)
                                               if os.path.isdir(os.path.join(workspace_dir, d))])

    # Detect frameworks
    frameworks = ['django', 'flask', 'fastapi', 'react', 'vue', 'angular', 'express', 'spring']
    for root, _, files in os.walk(root_path):
        for f in files:
            if f in ['requirements.txt', 'package.json']:
                path = os.path.join(root, f)
                try:
                    with open(path, 'r', encoding='utf-8') as fp:
                        content = fp.read()
                        for framework in frameworks:
                            if framework in content.lower():
                                details['framework_count'] += 1
                except Exception:
                    pass

    # Calculate score
    total_deps = details['total_dependencies']

    if total_deps < 50:
        score = 1.0
    elif total_deps < 100:
        score = 3.0
    elif total_deps < 200:
        score = 5.0
    elif total_deps < 400:
        score = 7.0
    else:
        score = 9.0

    # Adjust for frameworks
    if details['framework_count'] > 3:
        score += 1.0

    return min(score, 10.0), details


def calculate_knowledge_concentration(root_path: str) -> Tuple[float, Dict[str, any]]:
    """Calculate knowledge concentration score (0-10)."""
    score = 5.0  # Default middle value
    details = {
        'bus_factor': 1,
        'estimated_key_contributors': 1,
    }

    # Try to estimate from git if available
    try:
        import git
        repo = git.Repo(root_path)

        # Count unique authors
        authors = set()
        commit_counts = defaultdict(int)

        for commit in list(repo.iter_commits())[:500]:  # Sample last 500 commits
            if commit.author:
                authors.add(commit.author.name)
                commit_counts[commit.author.name] += 1

        num_authors = len(authors)
        details['estimated_key_contributors'] = num_authors

        if num_authors > 0:
            sorted_commits = sorted(commit_counts.values(), reverse=True)
            top_contributor_ratio = sorted_commits[0] / sum(sorted_commits)

            if num_authors >= 10:
                details['bus_factor'] = 3
                score = 2.0
            elif num_authors >= 5:
                details['bus_factor'] = 2
                score = 4.0
            else:
                details['bus_factor'] = 1
                score = 7.0

            # Adjust if knowledge is concentrated
            if top_contributor_ratio > 0.7:
                score += 2.0
            elif top_contributor_ratio > 0.5:
                score += 1.0

    except Exception:
        # Git not available or repo not git
        pass

    return min(score, 10.0), details


def calculate_codebase_size(root_path: str) -> Tuple[float, Dict[str, any]]:
    """Calculate codebase size factor score (0-10)."""
    score = 1.0
    total_files = 0
    total_lines = 0

    # Count files and lines
    skip = {'node_modules', 'venv', 'env', 'vendor', '__pycache__'}
    source_ext = ('.py', '.js', '.ts', '.java', '.go', '.rs', '.rb', '.php', '.swift', '.kt', '.scala')

    for root, _, files in os.walk(root_path):
        if any(part.startswith('.') or part in skip for part in Path(root).parts):
            continue
        for f in files:
            if f.startswith('.'):
                continue
            total_files += 1
            if f.endswith(source_ext):
                try:
                    with open(os.path.join(root, f), 'r', encoding='utf-8', errors='ignore') as fp:
                        total_lines += sum(1 for _ in fp)
                except Exception:
                    pass

    details = {
        'total_files': total_files,
        'total_lines': total_lines,
    }

    # Calculate score based on size
    if total_lines < 5000:
        score = 1.0
    elif total_lines < 20000:
        score = 2.0
    elif total_lines < 50000:
        score = 4.0
    elif total_lines < 100000:
        score = 6.0
    elif total_lines < 250000:
        score = 8.0
    else:
        score = 10.0

    return score, details
