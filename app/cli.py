from __future__ import annotations

"""Command-line interface for the generic Patent Q&A toolkit."""

import pathlib
from typing import Optional
import subprocess
import sys

import typer
import pandas as pd
from concurrent.futures import ThreadPoolExecutor, as_completed

from .loader import load_csv
from .embed import embed_chunks
from .match import find_matches
from .config import check_openai_key
from .questions import load_questions_csv, parse_questions_arg, DEFAULT_KEY_ITEMS, load_questions_with_assignee_parsing
from .explain import generate_explanation
from .assignee_matcher import get_publication_numbers_by_assignees, get_all_assignees_from_df
from .query_parser import get_assignee_filter_for_question

app = typer.Typer(add_completion=False, help="Patent Q&A Explorer CLI")

_DEFAULT_CSV = pathlib.Path("data/carrier_distributed_compute.csv")
_DEFAULT_MATCHES = pathlib.Path("matches.parquet")


def check_api_key():
    """Check if OpenAI API key is configured."""
    if not check_openai_key():
        typer.echo(
            "Error: OpenAI API key not found. Please set OPENAI_API_KEY environment variable or create a .env file.",
            err=True,
        )
        typer.echo("See setup_instructions.md for the required format.", err=True)
        raise typer.Exit(code=1)


@app.command()
def load(
    csv_path: Optional[list[pathlib.Path]] = typer.Option(
        None, "--csv-path", help="Path(s) to input patent CSV file(s). Can be specified multiple times."
    ),
    questions_csv: Optional[pathlib.Path] = typer.Option(
        None, help="Path to questions CSV (category,question or question)."
    ),
    questions: Optional[str] = typer.Option(
        None, help="Questions provided inline, separated by ';' or newlines."
    ),
    out: pathlib.Path = typer.Option(
        _DEFAULT_MATCHES, help="Path to output Parquet file with matches."
    ),
    batch_size: int = typer.Option(
        128, help="Batch size for embedding API calls."
    ),
    max_workers: int = typer.Option(
        10, help="Number of parallel threads to use for generating explanations."
    ),
    enforce_unique: bool = typer.Option(
        True, help="Ensure each patent appears at most once across all questions."
    ),
    top_k: int = typer.Option(
        100, help="Number of top matches to find per question."
    ),
    sim_threshold: Optional[float] = typer.Option(
        None, help="Similarity threshold (0.0-1.0). Defaults to 0.40 if not specified."
    ),
    enable_assignee_filtering: bool = typer.Option(
        True, help="Parse questions for company names and filter results by assignee."
    ),
):
    """Load CSV(s), build embeddings & matches, and write Parquet output."""
    check_api_key()

    # Handle CSV paths - use default if none provided
    if csv_path is None or len(csv_path) == 0:
        csv_paths = [_DEFAULT_CSV]
    else:
        csv_paths = csv_path

    # Validate all paths exist
    for path in csv_paths:
        if not path.exists():
            typer.echo(f"Error: CSV file {path} not found.", err=True)
            raise typer.Exit(code=1)

    # Set similarity threshold if provided
    if sim_threshold is not None:
        import os
        os.environ['SIM_THRESHOLD'] = str(sim_threshold)
        # Reload config to pick up new threshold
        import importlib
        from . import config as config_module
        importlib.reload(config_module)

    if len(csv_paths) == 1:
        typer.echo(f"Loading patents from {csv_paths[0]}…")
    else:
        typer.echo(f"Loading patents from {len(csv_paths)} CSV files…")

    try:
        df = load_csv(csv_paths)
        typer.echo(f"Loaded {len(df)} patents")
        
        # Load questions with optional assignee parsing
        assignee_metadata = {}
        assignee_constraints = {}

        if questions_csv is not None and enable_assignee_filtering:
            typer.echo("Parsing questions for assignee/company mentions…")
            key_items, assignee_metadata = load_questions_with_assignee_parsing(questions_csv)

            # Build assignee constraints dict: {question_text: [publication_numbers]}
            all_assignees = get_all_assignees_from_df(df)
            typer.echo(f"Found {len(all_assignees)} unique assignees in dataset")

            for original_question, parsed_info in assignee_metadata.items():
                if parsed_info.get('has_assignee_filter') and parsed_info.get('assignees'):
                    company_names = parsed_info['assignees']
                    pub_nums = get_publication_numbers_by_assignees(df, company_names)

                    if pub_nums:
                        # Map technical query to publication numbers
                        technical_query = parsed_info['technical_query']
                        assignee_constraints[technical_query] = list(pub_nums)
                        typer.echo(f"  ✓ '{original_question[:60]}...' → filtering to {len(pub_nums)} patents from {company_names}")
                    else:
                        typer.echo(f"  ⚠ '{original_question[:60]}...' → No patents found for {company_names}")

        elif questions_csv is not None:
            # Standard loading without assignee parsing
            key_items = load_questions_csv(questions_csv)
        elif questions:
            key_items = parse_questions_arg(questions)
        else:
            key_items = DEFAULT_KEY_ITEMS

        total_questions = sum(len(v) for v in key_items.values())
        typer.echo(f"Loaded {total_questions} questions across {len(key_items)} categories")

        typer.echo("Chunking & embedding… (this may take a while)")
        chunk_df = embed_chunks(df, batch_size=batch_size)
        typer.echo(f"Created {len(chunk_df)} chunks")

        typer.echo("Finding matches to questions…")
        if assignee_constraints:
            typer.echo(f"Applying assignee filters to {len(assignee_constraints)} questions")
            matches = find_matches(
                chunk_df,
                key_items=key_items,
                enforce_unique=enforce_unique,
                top_k=top_k,
                assignee_constraints=assignee_constraints
            )
        else:
            matches = find_matches(chunk_df, key_items=key_items, enforce_unique=enforce_unique, top_k=top_k)

        typer.echo(f"Found {len(matches)} matches")

        typer.echo(f"Pre-generating explanations for {len(matches)} matches using {max_workers} workers...")
        
        # Use a dictionary to map future to row index to preserve order
        future_to_index = {}
        explanations = [None] * len(matches)

        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            # Submitting tasks
            for index, row in matches.iterrows():
                future = executor.submit(generate_explanation, str(row['key_text']), str(row['chunk_text']))
                future_to_index[future] = index

            # Processing as tasks complete
            with typer.progressbar(as_completed(future_to_index), length=len(matches), label="Generating explanations") as progress:
                for future in progress:
                    index = future_to_index[future]
                    try:
                        explanation = future.result()
                        explanations[index] = explanation
                    except Exception as e:
                        typer.echo(f"Warning: Could not generate explanation for a match. Error: {e}", err=True)
                        # The placeholder is already in the list
        
        matches['explanation'] = explanations
        
        typer.echo(f"Writing {len(matches)} matches to {out}…")
        matches.to_parquet(out, index=False)
        typer.echo("✅ Processing complete!")
        typer.echo(f"📊 Next steps:")
        typer.echo(f"  • List categories: python -m app list-keys")
        typer.echo(f"  • Interactive walkthrough: python -m app walkthrough")
        typer.echo(f"  • Browse matches: python -m app walk --key 'Category Name'")
        typer.echo(f"  • Launch dashboard: python -m app dashboard")
        
    except Exception as e:
        typer.echo(f"Error during processing: {e}", err=True)
        raise typer.Exit(code=1)


@app.command()
def walk(
    key: str = typer.Option(..., "--key", help="Key consideration category"),
    top: int = typer.Option(10, "--top", help="Number of top matches to show"),
    matches_path: pathlib.Path = typer.Option(
        _DEFAULT_MATCHES, help="Path to matches.parquet file"
    ),
):
    """Interactively print top *K* matches for a given *key*."""
    if not matches_path.exists():
        typer.echo(
            f"Matches file {matches_path} not found. Run 'python -m app load' first.",
            err=True,
        )
        raise typer.Exit(code=1)

    matches = pd.read_parquet(matches_path)
    if key not in matches["key_name"].unique():
        available_keys = sorted(matches["key_name"].unique())
        typer.echo(f"❌ Key '{key}' not found in matches.", err=True)
        typer.echo(f"📋 Available keys:", err=True)
        for k in available_keys:
            typer.echo(f"  • {k}", err=True)
        raise typer.Exit(code=1)

    filtered_matches = matches[matches["key_name"] == key].copy()
    # Sort by similarity in descending order
    sorted_matches = filtered_matches.iloc[filtered_matches["similarity"].argsort()[::-1]]
    rows = sorted_matches.head(top)
    if rows.empty:
        typer.echo("No matches found.")
        raise typer.Exit()

    typer.echo(f"🔍 Top {len(rows)} matches for: {key}")
    typer.echo("=" * 80)
    
    # Pretty print
    for i, (_, r) in enumerate(rows.iterrows(), 1):
        pub = r["publication_number"]
        sim = f"{r['similarity']:.3f}"
        excerpt = str(r["chunk_text"]).replace("\n", " ")[:200] + "…"
        typer.echo(f"{i:2d}. {pub} | {sim} | {excerpt}")
        if 'explanation' in r and r['explanation']:
            typer.echo(f"   💡 Analysis: {r['explanation']}")


@app.command()
def walkthrough(
    matches_path: pathlib.Path = typer.Option(
        _DEFAULT_MATCHES, help="Path to matches.parquet file"
    ),
    min_similarity: float = typer.Option(0.5, help="Minimum similarity threshold"),
):
    """Interactive walkthrough of top patents for each key consideration."""
    check_api_key()
    
    if not matches_path.exists():
        typer.echo(
            f"Matches file {matches_path} not found. Run 'python -m app load' first.",
            err=True,
        )
        raise typer.Exit(code=1)

    matches = pd.read_parquet(matches_path)
    keys = sorted(matches["key_name"].unique())
    
    typer.echo("🎯 Patent Q&A Walkthrough")
    typer.echo("=" * 60)
    typer.echo(f"Found {len(keys)} key consideration categories")
    typer.echo(f"Total matches: {len(matches)}")
    typer.echo("")
    
    for i, key in enumerate(keys, 1):
        # Get top matches for this key
        key_matches = matches.loc[matches["key_name"] == key]
        filtered_matches = key_matches.loc[key_matches["similarity"] >= min_similarity]
        top_matches = filtered_matches.sort_values(by="similarity", ascending=False).head(3)
        
        if top_matches.empty:
            continue
            
        typer.echo(f"📋 {i}/{len(keys)}: {key}")
        typer.echo("-" * 50)
        
        for j, (_, match) in enumerate(top_matches.iterrows(), 1):
            typer.echo(f"  🔍 Patent {j}: {match['publication_number']} (similarity: {match['similarity']:.3f})")
            
            # Show excerpt
            excerpt = str(match['chunk_text'])[:300] + "..." if len(str(match['chunk_text'])) > 300 else str(match['chunk_text'])
            typer.echo(f"     📄 Excerpt: {excerpt}")
            
            # Display pre-computed explanation
            if 'explanation' in match and match['explanation']:
                typer.echo(f"     💡 Analysis: {match['explanation']}")
            else:
                typer.echo("     ⚠️  No analysis available for this patent.")
            
            typer.echo("")
        
        # Ask user if they want to continue
        if i < len(keys):
            continue_choice = typer.prompt("Continue to next category? [y/N]", default="y")
            if continue_choice.lower() not in ['y', 'yes']:
                break
        
        typer.echo("")


@app.command()
def report(
    key: str = typer.Option(..., "--key", help="Key consideration category"),
    out: pathlib.Path = typer.Option(..., "--out", help="Output Excel file"),
    matches_path: pathlib.Path = typer.Option(
        _DEFAULT_MATCHES, help="Path to matches.parquet file"
    ),
):
    """Export matches for *key* to an Excel report."""
    if not matches_path.exists():
        typer.echo(
            f"Matches file {matches_path} not found. Run 'python -m app load' first.",
            err=True,
        )
        raise typer.Exit(code=1)

    matches = pd.read_parquet(matches_path)
    filtered_matches = matches.loc[matches["key_name"] == key]
    rows = filtered_matches.sort_values(by="similarity", ascending=False)

    if rows.empty:
        typer.echo("No matches found for the given key.", err=True)
        raise typer.Exit(code=1)

    rows.to_excel(out, index=False)
    typer.echo(f"📄 Report written to {out} ({len(rows)} matches)")


@app.command()
def dashboard(
    matches_path: pathlib.Path = typer.Option(
        _DEFAULT_MATCHES, help="Path to matches.parquet file"
    ),
    port: int = typer.Option(8501, help="Port for the dashboard"),
):
    """Launch the interactive Streamlit dashboard."""
    if not matches_path.exists():
        typer.echo(
            f"Matches file {matches_path} not found. Run 'hvac_patents load' first.",
            err=True,
        )
        raise typer.Exit(code=1)
    
    try:
        # Import streamlit here to show better error message
        try:
            import streamlit
        except ImportError:
            typer.echo("Error: streamlit not installed. Run: pip install streamlit", err=True)
            raise typer.Exit(code=1)
            
        typer.echo(f"🚀 Launching dashboard on port {port}...")
        typer.echo(f"📊 Dashboard will open at: http://localhost:{port}")

        # Set environment variable for dashboard to use
        import os
        env = os.environ.copy()
        env['MATCHES_PATH'] = str(matches_path.absolute())

        # Run streamlit with the dashboard module
        subprocess.run([
            sys.executable, "-m", "streamlit", "run",
            str(pathlib.Path(__file__).parent / "dashboard.py"),
            "--server.port", str(port)
        ], env=env, check=True)
    except subprocess.CalledProcessError as e:
        typer.echo(f"Error launching dashboard: {e}", err=True)
        raise typer.Exit(code=1)
    except KeyboardInterrupt:
        typer.echo("\n👋 Dashboard stopped.")


@app.command()
def list_keys(
    matches_path: pathlib.Path = typer.Option(
        _DEFAULT_MATCHES, help="Path to matches.parquet file"
    ),
):
    """List all available key consideration categories."""
    if not matches_path.exists():
        typer.echo(
            f"Matches file {matches_path} not found. Run 'python -m app load' first.",
            err=True,
        )
        raise typer.Exit(code=1)
    
    matches = pd.read_parquet(matches_path)
    keys = sorted(matches["key_name"].unique())
    
    typer.echo("📋 Available key consideration categories:")
    typer.echo("=" * 50)
    for key in keys:
        count = len(matches[matches["key_name"] == key])
        typer.echo(f"  • {key} ({count} matches)")


@app.command()
def status():
    """Check system status and configuration."""
    typer.echo("🔧 Patent Q&A Explorer Status")
    typer.echo("=" * 40)
    
    # Check API key
    if check_openai_key():
        typer.echo("✅ OpenAI API key: Configured")
    else:
        typer.echo("❌ OpenAI API key: Missing")
        typer.echo("   Set OPENAI_API_KEY or create .env file")
    
    # Check data file
    if _DEFAULT_CSV.exists():
        df = pd.read_csv(_DEFAULT_CSV, nrows=1)
        typer.echo(f"✅ Data file: {_DEFAULT_CSV} (exists)")
    else:
        typer.echo(f"❌ Data file: {_DEFAULT_CSV} (missing)")
    
    # Check processed matches
    if _DEFAULT_MATCHES.exists():
        matches = pd.read_parquet(_DEFAULT_MATCHES)
        typer.echo(f"✅ Processed matches: {len(matches)} matches available")
    else:
        typer.echo("❌ Processed matches: Not yet processed")
        typer.echo("   Run 'python -m app load' to process data")


if __name__ == "__main__":
    app() 