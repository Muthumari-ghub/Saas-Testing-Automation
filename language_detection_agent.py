"""
Language Detection Agent
Purpose: Identify all programming languages and frameworks used in uploaded files or ZIP archives.
Rules: Static inspection only. No code execution. No file modification.
"""

import os
import re
import sys
import json
import zipfile
from pathlib import Path
from collections import defaultdict
from typing import Optional


# ---------------------------------------------------------------------------
# Extension → Language mapping
# ---------------------------------------------------------------------------
EXTENSION_LANGUAGE_MAP = {
    # Python
    ".py": "Python",
    ".pyw": "Python",
    ".pyi": "Python",
    # JavaScript / TypeScript
    ".js": "JavaScript",
    ".mjs": "JavaScript",
    ".cjs": "JavaScript",
    ".jsx": "JavaScript",
    ".ts": "TypeScript",
    ".tsx": "TypeScript",
    # Web
    ".html": "HTML",
    ".htm": "HTML",
    ".css": "CSS",
    ".scss": "SCSS",
    ".sass": "SASS",
    ".less": "LESS",
    # Java / JVM
    ".java": "Java",
    ".kt": "Kotlin",
    ".kts": "Kotlin",
    ".groovy": "Groovy",
    ".scala": "Scala",
    # C / C++
    ".c": "C",
    ".h": "C",
    ".cpp": "C++",
    ".cxx": "C++",
    ".cc": "C++",
    ".hpp": "C++",
    # C#
    ".cs": "C#",
    # Go
    ".go": "Go",
    # Rust
    ".rs": "Rust",
    # Ruby
    ".rb": "Ruby",
    # PHP
    ".php": "PHP",
    # Swift
    ".swift": "Swift",
    # Shell / Bash
    ".sh": "Shell",
    ".bash": "Shell",
    ".zsh": "Shell",
    ".fish": "Shell",
    # PowerShell
    ".ps1": "PowerShell",
    # SQL
    ".sql": "SQL",
    # R
    ".r": "R",
    ".R": "R",
    # Dart
    ".dart": "Dart",
    # Lua
    ".lua": "Lua",
    # Perl
    ".pl": "Perl",
    ".pm": "Perl",
    # Haskell
    ".hs": "Haskell",
    # Elixir
    ".ex": "Elixir",
    ".exs": "Elixir",
    # Erlang
    ".erl": "Erlang",
    # Clojure
    ".clj": "Clojure",
    ".cljs": "Clojure",
    # Markdown / Docs
    ".md": "Markdown",
    ".rst": "reStructuredText",
    ".txt": "Plain Text",
    # Config / Infra
    ".json": "JSON",
    ".yaml": "YAML",
    ".yml": "YAML",
    ".toml": "TOML",
    ".xml": "XML",
    ".ini": "INI",
    ".cfg": "Config",
    ".conf": "Config",
    ".env": "Env Config",
    ".tf": "Terraform",
    ".hcl": "HCL",
    ".proto": "Protobuf",
    ".graphql": "GraphQL",
    ".gql": "GraphQL",
    # Docker
    "Dockerfile": "Dockerfile",
    ".dockerfile": "Dockerfile",
    # Makefile
    "Makefile": "Makefile",
    ".mk": "Makefile",
    # Notebooks
    ".ipynb": "Jupyter Notebook",
}

# ---------------------------------------------------------------------------
# Framework / library detection rules
# ---------------------------------------------------------------------------
FRAMEWORK_RULES = [
    # --- Python ---
    {
        "name": "FastAPI",
        "language": "Python",
        "file_patterns": ["requirements.txt", "pyproject.toml", "setup.py", "Pipfile"],
        "content_patterns": [r"fastapi", r"from fastapi", r"import fastapi"],
    },
    {
        "name": "Flask",
        "language": "Python",
        "file_patterns": ["requirements.txt", "pyproject.toml", "setup.py", "Pipfile"],
        "content_patterns": [r"flask", r"from flask", r"import flask"],
    },
    {
        "name": "Django",
        "language": "Python",
        "file_patterns": ["requirements.txt", "pyproject.toml", "setup.py", "manage.py", "Pipfile"],
        "content_patterns": [r"django", r"from django", r"import django"],
    },
    {
        "name": "SQLAlchemy",
        "language": "Python",
        "file_patterns": ["requirements.txt", "pyproject.toml"],
        "content_patterns": [r"sqlalchemy", r"from sqlalchemy", r"import sqlalchemy"],
    },
    {
        "name": "Pydantic",
        "language": "Python",
        "file_patterns": ["requirements.txt", "pyproject.toml"],
        "content_patterns": [r"pydantic", r"from pydantic", r"import pydantic"],
    },
    {
        "name": "Celery",
        "language": "Python",
        "file_patterns": ["requirements.txt", "pyproject.toml"],
        "content_patterns": [r"celery", r"from celery", r"import celery"],
    },
    {
        "name": "pytest",
        "language": "Python",
        "file_patterns": ["requirements.txt", "pyproject.toml", "pytest.ini", "setup.cfg"],
        "content_patterns": [r"pytest", r"import pytest", r"from pytest"],
    },
    {
        "name": "NumPy",
        "language": "Python",
        "file_patterns": ["requirements.txt", "pyproject.toml"],
        "content_patterns": [r"numpy", r"import numpy", r"from numpy"],
    },
    {
        "name": "Pandas",
        "language": "Python",
        "file_patterns": ["requirements.txt", "pyproject.toml"],
        "content_patterns": [r"pandas", r"import pandas", r"from pandas"],
    },
    # --- JavaScript / TypeScript ---
    {
        "name": "React",
        "language": "JavaScript/TypeScript",
        "file_patterns": ["package.json"],
        "content_patterns": [r'"react"', r"from ['\"]react['\"]", r"require\(['\"]react['\"]"],
    },
    {
        "name": "Next.js",
        "language": "JavaScript/TypeScript",
        "file_patterns": ["package.json", "next.config.js", "next.config.ts"],
        "content_patterns": [r'"next"', r"from ['\"]next", r"require\(['\"]next"],
    },
    {
        "name": "Vue.js",
        "language": "JavaScript/TypeScript",
        "file_patterns": ["package.json", "vue.config.js"],
        "content_patterns": [r'"vue"', r"from ['\"]vue['\"]", r"require\(['\"]vue['\"]"],
    },
    {
        "name": "Angular",
        "language": "TypeScript",
        "file_patterns": ["package.json", "angular.json"],
        "content_patterns": [r'"@angular/core"', r"from ['\"]@angular"],
    },
    {
        "name": "Express",
        "language": "JavaScript",
        "file_patterns": ["package.json"],
        "content_patterns": [r'"express"', r"from ['\"]express['\"]", r"require\(['\"]express['\"]"],
    },
    {
        "name": "Node.js",
        "language": "JavaScript",
        "file_patterns": ["package.json", ".nvmrc", ".node-version"],
        "content_patterns": [r'"node":', r"require\(['\"]path['\"]", r"process\.env"],
    },
    {
        "name": "NestJS",
        "language": "TypeScript",
        "file_patterns": ["package.json", "nest-cli.json"],
        "content_patterns": [r'"@nestjs/core"', r"from ['\"]@nestjs"],
    },
    {
        "name": "Jest",
        "language": "JavaScript/TypeScript",
        "file_patterns": ["package.json", "jest.config.js", "jest.config.ts"],
        "content_patterns": [r'"jest"', r"from ['\"]jest['\"]", r"describe\(", r"it\(", r"expect\("],
    },
    {
        "name": "Vite",
        "language": "JavaScript/TypeScript",
        "file_patterns": ["package.json", "vite.config.js", "vite.config.ts"],
        "content_patterns": [r'"vite"', r"from ['\"]vite['\"]"],
    },
    {
        "name": "Webpack",
        "language": "JavaScript",
        "file_patterns": ["package.json", "webpack.config.js"],
        "content_patterns": [r'"webpack"', r"require\(['\"]webpack['\"]"],
    },
    {
        "name": "Tailwind CSS",
        "language": "CSS",
        "file_patterns": ["tailwind.config.js", "tailwind.config.ts", "package.json"],
        "content_patterns": [r'"tailwindcss"', r"@tailwind base", r"@tailwind utilities"],
    },
    # --- Java ---
    {
        "name": "Spring Boot",
        "language": "Java",
        "file_patterns": ["pom.xml", "build.gradle"],
        "content_patterns": [r"spring-boot", r"@SpringBootApplication", r"org\.springframework"],
    },
    {
        "name": "Maven",
        "language": "Java",
        "file_patterns": ["pom.xml"],
        "content_patterns": [r"<groupId>", r"<artifactId>"],
    },
    {
        "name": "Gradle",
        "language": "Java/Kotlin",
        "file_patterns": ["build.gradle", "build.gradle.kts"],
        "content_patterns": [r"apply plugin:", r"dependencies \{", r"implementation ['\"]"],
    },
    # --- DevOps ---
    {
        "name": "Docker",
        "language": "DevOps",
        "file_patterns": ["Dockerfile", "docker-compose.yml", "docker-compose.yaml", ".dockerignore"],
        "content_patterns": [r"FROM ", r"RUN ", r"COPY ", r"ENTRYPOINT", r"CMD "],
    },
    {
        "name": "Docker Compose",
        "language": "DevOps",
        "file_patterns": ["docker-compose.yml", "docker-compose.yaml"],
        "content_patterns": [r"services:", r"image:", r"build:"],
    },
    {
        "name": "GitHub Actions",
        "language": "DevOps",
        "file_patterns": [],  # detected by path
        "content_patterns": [r"on:", r"jobs:", r"steps:", r"uses: actions/"],
        "path_patterns": [r"\.github/workflows/.*\.ya?ml$"],
    },
    {
        "name": "Kubernetes",
        "language": "DevOps",
        "file_patterns": [],
        "content_patterns": [r"apiVersion:", r"kind: Deployment", r"kind: Service", r"kind: Pod"],
    },
    {
        "name": "Terraform",
        "language": "DevOps",
        "file_patterns": [],
        "content_patterns": [r"resource \"", r"provider \"", r"terraform {"],
    },
    # --- Ruby ---
    {
        "name": "Ruby on Rails",
        "language": "Ruby",
        "file_patterns": ["Gemfile"],
        "content_patterns": [r"gem ['\"]rails['\"]", r"Rails\.application"],
    },
    # --- PHP ---
    {
        "name": "Laravel",
        "language": "PHP",
        "file_patterns": ["composer.json"],
        "content_patterns": [r"laravel/framework", r"Illuminate\\"],
    },
    # --- Go ---
    {
        "name": "Gin",
        "language": "Go",
        "file_patterns": ["go.mod"],
        "content_patterns": [r"gin-gonic/gin", r'"github.com/gin-gonic/gin"'],
    },
    {
        "name": "Go Modules",
        "language": "Go",
        "file_patterns": ["go.mod", "go.sum"],
        "content_patterns": [r"^module ", r"^go \d+\.\d+"],
    },
    # --- Rust ---
    {
        "name": "Cargo (Rust)",
        "language": "Rust",
        "file_patterns": ["Cargo.toml"],
        "content_patterns": [r"\[package\]", r"\[dependencies\]"],
    },
]

# ---------------------------------------------------------------------------
# File classification helpers
# ---------------------------------------------------------------------------
TEST_PATTERNS = [
    r"test_.*\.py$", r".*_test\.py$",
    r".*\.test\.(js|ts|jsx|tsx)$", r".*\.spec\.(js|ts|jsx|tsx)$",
    r"tests?/", r"__tests__/",
    r".*Test\.java$", r".*Spec\.rb$",
]

CONFIG_EXTENSIONS = {
    ".json", ".yaml", ".yml", ".toml", ".ini", ".cfg", ".conf",
    ".env", ".tf", ".hcl", ".xml",
}

CONFIG_FILENAMES = {
    "dockerfile", "makefile", ".dockerignore", ".gitignore", ".gitattributes",
    ".editorconfig", ".prettierrc", ".eslintrc", ".eslintignore",
    "package.json", "package-lock.json", "yarn.lock", "pnpm-lock.yaml",
    "requirements.txt", "pipfile", "pipfile.lock", "pyproject.toml",
    "setup.py", "setup.cfg", "poetry.lock",
    "go.mod", "go.sum", "cargo.toml", "cargo.lock",
    "pom.xml", "build.gradle", "build.gradle.kts", "gemfile", "gemfile.lock",
    "composer.json", "composer.lock",
    ".nvmrc", ".node-version", ".python-version",
    "tsconfig.json", "jsconfig.json",
    "jest.config.js", "jest.config.ts",
    "next.config.js", "next.config.ts", "vite.config.js", "vite.config.ts",
    "webpack.config.js", "tailwind.config.js", "tailwind.config.ts",
    "nginx.conf", "apache.conf",
}

NON_CODE_EXTENSIONS = {
    ".md", ".rst", ".txt", ".pdf", ".png", ".jpg", ".jpeg", ".gif",
    ".svg", ".ico", ".woff", ".woff2", ".ttf", ".eot", ".mp4", ".mp3",
    ".zip", ".tar", ".gz", ".lock",
}


# ---------------------------------------------------------------------------
# Core Agent
# ---------------------------------------------------------------------------

class LanguageDetectionAgent:
    def __init__(self):
        self.files: dict[str, Optional[str]] = {}  # path → content (None if binary)

    # ------------------------------------------------------------------
    # Ingestion
    # ------------------------------------------------------------------

    def load_path(self, path: str) -> None:
        p = Path(path)
        if not p.exists():
            raise FileNotFoundError(f"Path not found: {path}")
        if p.is_file():
            if path.endswith(".zip"):
                self._load_zip(path)
            else:
                self._load_file(path, p.name)
        elif p.is_dir():
            self._load_directory(path)

    def _load_zip(self, zip_path: str) -> None:
        with zipfile.ZipFile(zip_path, "r") as zf:
            for member in zf.infolist():
                if member.is_dir():
                    continue
                name = member.filename
                try:
                    raw = zf.read(member)
                    content = raw.decode("utf-8", errors="replace")
                except Exception:
                    content = None
                self.files[name] = content

    def _load_file(self, filepath: str, display_name: str) -> None:
        try:
            with open(filepath, "r", encoding="utf-8", errors="replace") as f:
                content = f.read()
        except Exception:
            content = None
        self.files[display_name] = content

    def _load_directory(self, dir_path: str) -> None:
        base = Path(dir_path)
        for p in base.rglob("*"):
            if p.is_file():
                rel = str(p.relative_to(base))
                try:
                    content = p.read_text(encoding="utf-8", errors="replace")
                except Exception:
                    content = None
                self.files[rel] = content

    # ------------------------------------------------------------------
    # Language detection
    # ------------------------------------------------------------------

    def _detect_language(self, filepath: str, content: Optional[str]) -> Optional[str]:
        name = Path(filepath).name
        suffix = Path(filepath).suffix.lower()

        # Exact filename match first (Dockerfile, Makefile, etc.)
        lang = EXTENSION_LANGUAGE_MAP.get(name)
        if lang:
            return lang

        # Extension match
        lang = EXTENSION_LANGUAGE_MAP.get(suffix)
        if lang:
            return lang

        # Shebang detection as fallback
        if content:
            first_line = content.splitlines()[0] if content else ""
            if first_line.startswith("#!"):
                if "python" in first_line:
                    return "Python"
                if "node" in first_line:
                    return "JavaScript"
                if "bash" in first_line or "sh" in first_line:
                    return "Shell"
                if "ruby" in first_line:
                    return "Ruby"
                if "perl" in first_line:
                    return "Perl"

        return None

    # ------------------------------------------------------------------
    # Framework detection
    # ------------------------------------------------------------------

    def _detect_frameworks(self) -> list[dict]:
        detected = {}

        for rule in FRAMEWORK_RULES:
            framework = rule["name"]
            evidence_list = []

            for filepath, content in self.files.items():
                filename = Path(filepath).name.lower()
                original_filename = Path(filepath).name

                # Check file name match
                file_matched = original_filename in rule["file_patterns"] or \
                               filename in [f.lower() for f in rule["file_patterns"]]

                # Check path pattern (e.g., .github/workflows/)
                path_matched = False
                for pp in rule.get("path_patterns", []):
                    if re.search(pp, filepath, re.IGNORECASE):
                        path_matched = True
                        evidence_list.append(f"Path match: {filepath}")
                        break

                if content and (file_matched or path_matched):
                    for pattern in rule["content_patterns"]:
                        if re.search(pattern, content, re.IGNORECASE):
                            evidence_list.append(f"{filepath} (pattern: `{pattern}`)")
                            break

                # Also scan ALL source files for import patterns (not just known config files)
                elif content and not file_matched:
                    src_ext = Path(filepath).suffix.lower()
                    if src_ext in {".py", ".js", ".ts", ".jsx", ".tsx", ".rb", ".go", ".java", ".php"}:
                        for pattern in rule["content_patterns"]:
                            if re.search(pattern, content, re.IGNORECASE):
                                evidence_list.append(f"{filepath} (import pattern: `{pattern}`)")
                                break

            if evidence_list and framework not in detected:
                detected[framework] = {
                    "name": framework,
                    "language_context": rule["language"],
                    "evidence": evidence_list[:3],  # limit to 3 examples
                }

        return list(detected.values())

    # ------------------------------------------------------------------
    # File classification
    # ------------------------------------------------------------------

    def _classify_file(self, filepath: str) -> str:
        name = Path(filepath).name.lower()
        suffix = Path(filepath).suffix.lower()

        # Non-code
        if suffix in NON_CODE_EXTENSIONS:
            return "non-code"

        # Config/infra check
        if name in CONFIG_FILENAMES or suffix in CONFIG_EXTENSIONS:
            return "config"

        # GitHub Actions
        if re.search(r"\.github/workflows/", filepath, re.IGNORECASE):
            return "config"

        # Test files
        for pattern in TEST_PATTERNS:
            if re.search(pattern, filepath, re.IGNORECASE):
                return "test"

        # Default: source
        lang = self._detect_language(filepath, self.files.get(filepath))
        if lang:
            return "source"

        return "non-code"

    # ------------------------------------------------------------------
    # Project type inference
    # ------------------------------------------------------------------

    def _infer_project_type(self, language_counts: dict, framework_names: list[str]) -> str:
        languages = set(language_counts.keys())
        frontend_langs = {"JavaScript", "TypeScript", "HTML", "CSS", "SCSS", "SASS"}
        backend_langs = {"Python", "Java", "Go", "Rust", "Ruby", "PHP", "C#", "Elixir", "Erlang"}
        frontend_frameworks = {"React", "Vue.js", "Angular", "Next.js"}
        backend_frameworks = {"FastAPI", "Flask", "Django", "Spring Boot", "Express", "NestJS", "Gin", "Laravel", "Ruby on Rails"}

        has_frontend = bool(languages & frontend_langs) or bool(set(framework_names) & frontend_frameworks)
        has_backend = bool(languages & backend_langs) or bool(set(framework_names) & backend_frameworks)

        if has_frontend and has_backend:
            return "Full-stack"
        if has_frontend:
            return "Frontend"
        if has_backend:
            return "Backend"

        infra_langs = {"Dockerfile", "HCL", "Terraform", "YAML", "Shell"}
        if languages & infra_langs:
            return "DevOps / Infrastructure"

        return "Mixed / Undetermined"

    # ------------------------------------------------------------------
    # Main analysis entry point
    # ------------------------------------------------------------------

    def analyze(self) -> dict:
        if not self.files:
            return {"error": "No files loaded for analysis."}

        # Language detection
        language_file_map: dict[str, list[str]] = defaultdict(list)
        for filepath in self.files:
            lang = self._detect_language(filepath, self.files[filepath])
            if lang:
                language_file_map[lang].append(filepath)

        # Framework detection
        frameworks = self._detect_frameworks()
        framework_names = [f["name"] for f in frameworks]

        # File classification
        source_files, test_files, config_files, non_code_files = [], [], [], []
        for filepath in self.files:
            cls = self._classify_file(filepath)
            if cls == "source":
                source_files.append(filepath)
            elif cls == "test":
                test_files.append(filepath)
            elif cls == "config":
                config_files.append(filepath)
            else:
                non_code_files.append(filepath)

        # Project type
        language_counts = {lang: len(files) for lang, files in language_file_map.items()}
        project_type = self._infer_project_type(language_counts, framework_names)

        # Missing common files check
        all_filenames_lower = {Path(f).name.lower() for f in self.files}
        missing = []
        if "python" in [l.lower() for l in language_counts]:
            if "requirements.txt" not in all_filenames_lower and "pyproject.toml" not in all_filenames_lower:
                missing.append("requirements.txt or pyproject.toml (Python dependency file)")
            if "readme.md" not in all_filenames_lower:
                missing.append("README.md")
        if any(f in all_filenames_lower for f in ["package.json"]):
            if ".gitignore" not in all_filenames_lower:
                missing.append(".gitignore")
        if "dockerfile" in all_filenames_lower and "docker-compose.yml" not in all_filenames_lower \
                and "docker-compose.yaml" not in all_filenames_lower:
            missing.append("docker-compose.yml (Dockerfile present but no Compose file)")

        # Unusual patterns
        observations = []
        if len(language_counts) > 4:
            observations.append(
                f"Multi-language project detected ({len(language_counts)} languages). "
                "Verify each language is intentional and not build artifacts."
            )
        if not test_files:
            observations.append("No test files detected. Consider adding unit/integration tests.")
        if "Python" in language_counts and "JavaScript" in language_counts:
            observations.append("Python and JavaScript both present — likely a full-stack or API + frontend project.")
        if "Jupyter Notebook" in language_counts:
            observations.append("Jupyter Notebook files detected — likely a data science or ML project.")

        return {
            "project_overview": {
                "project_type": project_type,
                "total_files_scanned": len(self.files),
                "languages_detected": sorted(language_counts.keys()),
            },
            "languages_identified": [
                {
                    "language": lang,
                    "file_count": len(files),
                    "example_files": files[:3],
                }
                for lang, files in sorted(language_file_map.items(), key=lambda x: -len(x[1]))
            ],
            "frameworks_libraries": frameworks,
            "file_classification": {
                "source_code_files": {"count": len(source_files), "examples": source_files[:5]},
                "test_files": {"count": len(test_files), "examples": test_files[:5]},
                "config_infra_files": {"count": len(config_files), "examples": config_files[:5]},
                "non_code_files": {"count": len(non_code_files), "examples": non_code_files[:5]},
            },
            "observations": {
                "missing_common_files": missing,
                "unusual_patterns": observations,
            },
        }

    # ------------------------------------------------------------------
    # Report rendering
    # ------------------------------------------------------------------

    def render_report(self, result: dict) -> str:
        if "error" in result:
            return f"ERROR: {result['error']}"

        lines = []
        sep = "-" * 60

        # 1. Project Overview
        lines.append("=" * 60)
        lines.append("LANGUAGE DETECTION AGENT - ANALYSIS REPORT")
        lines.append("=" * 60)
        lines.append("")
        lines.append("1. PROJECT OVERVIEW")
        lines.append(sep)
        ov = result["project_overview"]
        lines.append(f"   Project Type         : {ov['project_type']}")
        lines.append(f"   Total Files Scanned  : {ov['total_files_scanned']}")
        lines.append(f"   Languages Detected   : {', '.join(ov['languages_detected']) or 'None'}")
        lines.append("")

        # 2. Languages Identified
        lines.append("2. LANGUAGES IDENTIFIED")
        lines.append(sep)
        for lang in result["languages_identified"]:
            lines.append(f"   Language      : {lang['language']}")
            lines.append(f"   File Count    : {lang['file_count']}")
            lines.append(f"   Example Files : {', '.join(lang['example_files']) or 'N/A'}")
            lines.append("")

        # 3. Frameworks & Libraries
        lines.append("3. FRAMEWORKS & LIBRARIES DETECTED")
        lines.append(sep)
        if result["frameworks_libraries"]:
            for fw in result["frameworks_libraries"]:
                lines.append(f"   Framework     : {fw['name']}")
                lines.append(f"   Context       : {fw['language_context']}")
                lines.append(f"   Evidence      :")
                for ev in fw["evidence"]:
                    lines.append(f"      - {ev}")
                lines.append("")
        else:
            lines.append("   No frameworks detected.")
            lines.append("")

        # 4. File Classification
        lines.append("4. FILE CLASSIFICATION SUMMARY")
        lines.append(sep)
        fc = result["file_classification"]
        for label, key in [
            ("Source Code Files", "source_code_files"),
            ("Test Files", "test_files"),
            ("Config / Infra Files", "config_infra_files"),
            ("Non-code Files", "non_code_files"),
        ]:
            data = fc[key]
            examples = ", ".join(data["examples"]) if data["examples"] else "N/A"
            lines.append(f"   {label:<22}: {data['count']} file(s)")
            if data["examples"]:
                lines.append(f"   {'Examples':<22}: {examples}")
        lines.append("")

        # 5. Observations
        lines.append("5. OBSERVATIONS")
        lines.append(sep)
        obs = result["observations"]
        if obs["missing_common_files"]:
            lines.append("   Missing Common Files:")
            for m in obs["missing_common_files"]:
                lines.append(f"      - {m}")
        else:
            lines.append("   Missing Common Files : None detected.")

        if obs["unusual_patterns"]:
            lines.append("   Unusual Patterns / Notes:")
            for note in obs["unusual_patterns"]:
                lines.append(f"      - {note}")
        else:
            lines.append("   Unusual Patterns     : None.")

        lines.append("")
        lines.append("=" * 60)
        lines.append("END OF REPORT")
        lines.append("=" * 60)

        return "\n".join(lines)


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

def main():
    if len(sys.argv) < 2:
        print("Usage: python language_detection_agent.py <file_or_zip_or_directory>")
        print("")
        print("Examples:")
        print("  python language_detection_agent.py myproject.zip")
        print("  python language_detection_agent.py ./myproject/")
        print("  python language_detection_agent.py main.py")
        sys.exit(1)

    target = sys.argv[1]
    agent = LanguageDetectionAgent()

    print(f"Loading: {target}")
    agent.load_path(target)
    print(f"Files loaded: {len(agent.files)}")
    print("")

    result = agent.analyze()

    # Print human-readable report
    print(agent.render_report(result))

    # Optionally save JSON output
    if "--json" in sys.argv:
        json_path = "detection_report.json"
        with open(json_path, "w") as f:
            json.dump(result, f, indent=2)
        print(f"\nJSON report saved to: {json_path}")


if __name__ == "__main__":
    main()
