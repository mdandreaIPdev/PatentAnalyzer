"""Test script for assignee-aware question parsing and filtering.

This script tests the new assignee filtering functionality with example questions.
"""

import sys
from pathlib import Path

# Add app to path
sys.path.insert(0, str(Path(__file__).parent))

from app.query_parser import extract_assignees_from_question
from app.assignee_matcher import find_matching_assignees, get_all_assignees_from_df
from app.loader import load_csv


def test_query_parsing():
    """Test that the LLM correctly extracts company names from questions."""
    print("=" * 80)
    print("TEST 1: Query Parsing (LLM-based assignee extraction)")
    print("=" * 80)

    test_questions = [
        "Has Moen devised a contactless solution for adjusting temperature?",
        "Are big tech companies (Google, Apple, Samsung) filing patents in connected home plumbing?",
        "What are the latest smart water valve technologies?",
        "What patent demonstrates a touchless faucet from Kohler?",
    ]

    for question in test_questions:
        print(f"\n📝 Question: {question}")
        result = extract_assignees_from_question(question)
        print(f"   Companies extracted: {result['assignees']}")
        print(f"   Technical query: {result['technical_query']}")
        print(f"   Filter should apply: {result['has_assignee_filter']}")


def test_assignee_matching():
    """Test fuzzy matching of company names to standardized assignees."""
    print("\n\n" + "=" * 80)
    print("TEST 2: Assignee Matching (Fuzzy string matching)")
    print("=" * 80)

    # Load a sample CSV to get real assignee names
    csv_files = [
        Path("Masco 1-1000.CSV"),
        Path("Masco 1001-2000.CSV"),
    ]

    # Check which files exist
    existing_files = [f for f in csv_files if f.exists()]
    if not existing_files:
        print("\n⚠️  No CSV files found. Skipping assignee matching test.")
        return

    print(f"\nLoading patent data from {len(existing_files)} files...")
    df = load_csv(existing_files)
    all_assignees = get_all_assignees_from_df(df)
    print(f"Found {len(all_assignees)} unique assignees in dataset")

    # Test matching
    test_cases = [
        ["Moen"],
        ["Google"],
        ["Kohler"],
        ["Samsung"],
        ["Fortune Brands"],
    ]

    for company_names in test_cases:
        print(f"\n🔍 Searching for: {company_names}")
        matches = find_matching_assignees(company_names, all_assignees)
        if matches:
            print(f"   ✓ Found {len(matches)} matches:")
            for match in matches[:5]:  # Show first 5
                print(f"     - {match}")
            if len(matches) > 5:
                print(f"     ... and {len(matches) - 5} more")
        else:
            print("   ✗ No matches found")


def test_end_to_end():
    """Test the complete workflow: parse question → match assignees → filter patents."""
    print("\n\n" + "=" * 80)
    print("TEST 3: End-to-End Workflow")
    print("=" * 80)

    # Load patent data
    csv_files = [
        Path("Masco 1-1000.CSV"),
    ]

    existing_files = [f for f in csv_files if f.exists()]
    if not existing_files:
        print("\n⚠️  No CSV files found. Skipping end-to-end test.")
        return

    print(f"\nLoading patent data from {existing_files[0]}...")
    df = load_csv(existing_files[0])
    all_assignees = get_all_assignees_from_df(df)

    # Test question
    question = "Has Moen devised contactless temperature control solutions?"

    print(f"\n📝 Question: {question}")

    # Step 1: Parse question
    parsed = extract_assignees_from_question(question)
    print(f"\n1️⃣  Parsed question:")
    print(f"   Companies: {parsed['assignees']}")
    print(f"   Technical query: {parsed['technical_query']}")

    # Step 2: Match assignees
    if parsed['assignees']:
        matches = find_matching_assignees(parsed['assignees'], all_assignees)
        print(f"\n2️⃣  Matched standardized assignees:")
        for match in matches:
            print(f"   - {match}")

        # Step 3: Filter patents
        if matches:
            from app.assignee_matcher import filter_patents_by_assignees
            filtered_df = filter_patents_by_assignees(df, matches)
            print(f"\n3️⃣  Filtered patents:")
            print(f"   Total patents in dataset: {len(df)}")
            print(f"   Patents from matched assignees: {len(filtered_df)}")
            print(f"   Reduction: {(1 - len(filtered_df)/len(df)) * 100:.1f}%")

            if not filtered_df.empty:
                print(f"\n   Sample patents:")
                for i, pub_num in enumerate(filtered_df['Publication Number'].head(3)):
                    print(f"     {i+1}. {pub_num}")


def main():
    """Run all tests."""
    print("\n🧪 Testing Assignee-Aware Question Filtering")
    print("=" * 80)

    try:
        test_query_parsing()
        test_assignee_matching()
        test_end_to_end()

        print("\n\n" + "=" * 80)
        print("✅ All tests completed!")
        print("=" * 80)
        print("\nNext steps:")
        print("1. Run: python -m app load --csv-path 'Masco 1-1000.CSV' --questions-csv patent_questions_by_category.csv")
        print("2. Check the output for assignee filtering messages")
        print("3. Launch dashboard: python -m app dashboard")

    except Exception as e:
        print(f"\n\n❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
