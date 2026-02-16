from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

setup(
    name="onboarding-complexity",
    version="0.1.0",
    author="Glue",
    description="Estimate developer onboarding time from repository structure",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/glue-tools-ai/onboarding-complexity",
    packages=find_packages(),
    classifiers=[
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
    ],
    python_requires=">=3.8",
    install_requires=[
        "gitpython>=3.1.0",
        "click>=8.0.0",
        "rich>=10.0.0",
    ],
    entry_points={
        "console_scripts": [
            "onboarding-complexity=onboarding_complexity.cli:main",
        ],
    },
)
