#!/usr/bin/env python3
"""
PDF Generation Script for Literature Reviews
Converts markdown files to professionally formatted PDFs with proper styling.
"""

import argparse
import os
import subprocess
import sys
from pathlib import Path

def generate_pdf(
    markdown_file: str,
    output_pdf: str = None,
    citation_style: str = "apa",
    template: str = None,
    toc: bool = True,
    number_sections: bool = True
) -> bool:
    """
    Generate a PDF from a markdown file using pandoc.

    Args:
        markdown_file: Path to the markdown file
        output_pdf: Path for output PDF (defaults to same name as markdown)
        citation_style: Citation style (apa, nature, chicago, etc.)
        template: Path to custom LaTeX template
        toc: Include table of contents
        number_sections: Number the sections

    Returns:
        True if successful, False otherwise
    """

    # Verify markdown file exists
    if not os.path.exists(markdown_file):
        print(f"Error: Markdown file not found: {markdown_file}")
        return False

    # Set default output path
    if output_pdf is None:
        output_pdf = Path(markdown_file).with_suffix('.pdf')

    # Check if pandoc is installed
    try:
        subprocess.run(['pandoc', '--version'], capture_output=True, check=True)
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("Error: pandoc is not installed.")
        print("Install with: brew install pandoc (macOS) or apt-get install pandoc (Linux)")
        return False

    # Build pandoc command
    cmd = [
        'pandoc',
        markdown_file,
        '-o', str(output_pdf),
        '--pdf-engine=xelatex',  # Better Unicode support
        '-V', 'geometry:margin=1in',
        '-V', 'fontsize=11pt',
        '-V', 'colorlinks=true',
        '-V', 'linkcolor=blue',
        '-V', 'urlcolor=blue',
        '-V', 'citecolor=blue',
    ]

    # Add table of contents
    if toc:
        cmd.extend(['--toc', '--toc-depth=3'])

    # Add section numbering
    if number_sections:
        cmd.append('--number-sections')

    # Add citation processing if bibliography exists
    bib_file = Path(markdown_file).with_suffix('.bib')
    if bib_file.exists():
        cmd.extend([
            '--citeproc',
            '--bibliography', str(bib_file),
            '--csl', f'{citation_style}.csl' if not citation_style.endswith('.csl') else citation_style
        ])

    # Add custom template if provided
    if template and os.path.exists(template):
        cmd.extend(['--template', template])

    # Execute pandoc
    try:
        print(f"Generating PDF: {output_pdf}")
        print(f"Command: {' '.join(cmd)}")
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        print(f"[OK] PDF generated successfully: {output_pdf}")
        return True
    except subprocess.CalledProcessError as e:
        print(f"Error generating PDF:")
        print(f"STDOUT: {e.stdout}")
        print(f"STDERR: {e.stderr}")
        return False

def check_dependencies():
    """Check if required dependencies are installed."""
    dependencies = {
        'pandoc': 'pandoc --version',
        'xelatex': 'xelatex --version'
    }

    missing = []
    for name, cmd in dependencies.items():
        try:
            subprocess.run(cmd.split(), capture_output=True, check=True)
            print(f"[OK] {name} is installed")
        except (subprocess.CalledProcessError, FileNotFoundError):
            print(f"[FAIL] {name} is NOT installed")
            missing.append(name)

    if missing:
        print("\n" + "="*60)
        print("Missing dependencies:")
        for dep in missing:
            if dep == 'pandoc':
                print("  - pandoc: brew install pandoc (macOS) or apt-get install pandoc (Linux)")
            elif dep == 'xelatex':
                print("  - xelatex: brew install --cask mactex (macOS) or apt-get install texlive-xetex (Linux)")
        return False

    return True

def main():
    """Command-line interface."""
    parser = argparse.ArgumentParser(
        description="Convert a literature review Markdown file to a formatted PDF via pandoc and XeLaTeX."
    )
    parser.add_argument("markdown_file", nargs="?", help="Input Markdown file")
    parser.add_argument("output_pdf", nargs="?", help="Output PDF path (default: <input>.pdf)")
    parser.add_argument("--citation-style", default="apa", help="Citation style / CSL name (default: apa)")
    parser.add_argument("--template", default=None, help="Path to custom LaTeX template")
    parser.add_argument("--no-toc", action="store_true", help="Disable table of contents")
    parser.add_argument("--no-numbers", action="store_true", help="Disable section numbering")
    parser.add_argument("--check-deps", action="store_true", help="Check if pandoc and xelatex are installed")
    args = parser.parse_args()

    if args.check_deps:
        sys.exit(0 if check_dependencies() else 1)

    if not args.markdown_file:
        parser.error("markdown_file is required unless --check-deps is set")

    success = generate_pdf(
        args.markdown_file,
        args.output_pdf,
        citation_style=args.citation_style,
        template=args.template,
        toc=not args.no_toc,
        number_sections=not args.no_numbers,
    )

    sys.exit(0 if success else 1)

if __name__ == "__main__":
    main()
