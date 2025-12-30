from __future__ import annotations

"""Parse natural language questions to extract assignee constraints.

This module uses an LLM to intelligently extract company/assignee mentions
from user questions and map them to standardized assignee names in the dataset.

Example:
    "Has Moen devised a contactless solution?"
    → assignees: ["Moen"], technical_query: "contactless solution"

    "Are Google, Apple, or Samsung filing patents in connected homes?"
    → assignees: ["Google", "Apple", "Samsung"], technical_query: "connected homes"
"""

from typing import Dict, List, Optional, Tuple
import json
from openai import OpenAI


# Lazily initialize OpenAI client
_client: OpenAI | None = None


def _get_client() -> OpenAI:
    global _client
    if _client is None:
        _client = OpenAI()
    return _client


def extract_assignees_from_question(question: str) -> Dict[str, any]:
    """Use LLM to extract company/assignee names from a natural language question.

    Args:
        question: Natural language question that may contain company names

    Returns:
        Dictionary with keys:
        - 'assignees': List[str] of company names mentioned (empty if none)
        - 'technical_query': str, the question with company names removed
        - 'original_question': str, the original question

    Examples:
        >>> extract_assignees_from_question("Has Moen devised contactless temp control?")
        {
            'assignees': ['Moen'],
            'technical_query': 'contactless temperature control',
            'original_question': 'Has Moen devised contactless temp control?'
        }

        >>> extract_assignees_from_question("What are contactless solutions?")
        {
            'assignees': [],
            'technical_query': 'contactless solutions',
            'original_question': 'What are contactless solutions?'
        }
    """
    system_prompt = """You are an expert at parsing patent search queries to extract company and assignee information.

Your task: Given a natural language question, identify any company, organization, or assignee names mentioned.

Return a JSON object with these fields:
1. "assignees": Array of company/organization names found (empty array if none)
2. "technical_query": The core technical question with company names removed
3. "has_assignee_filter": Boolean indicating if assignee filtering should be applied

Rules:
- Extract ALL company names, brands, and organizations mentioned
- Handle informal names (e.g., "Google" even if formal name is "Google LLC")
- Recognize phrases like "big tech companies (Google, Apple, Samsung)" as assignee lists
- If a question asks about "companies" or "manufacturers" in general, set has_assignee_filter to false
- The technical_query should preserve the core technical question but remove company-specific context
- Be generous in identifying assignees - if unsure, include it

Examples:

Input: "Has Moen devised a contactless solution for temperature control?"
Output: {
  "assignees": ["Moen"],
  "technical_query": "contactless solution for temperature control",
  "has_assignee_filter": true
}

Input: "Are Google, Apple, or Samsung filing patents in connected home plumbing?"
Output: {
  "assignees": ["Google", "Apple", "Samsung"],
  "technical_query": "patents in connected home plumbing",
  "has_assignee_filter": true
}

Input: "What are the latest smart water valve technologies?"
Output: {
  "assignees": [],
  "technical_query": "latest smart water valve technologies",
  "has_assignee_filter": false
}

Input: "What patent demonstrates touchless faucets from major manufacturers?"
Output: {
  "assignees": [],
  "technical_query": "patent demonstrates touchless faucets",
  "has_assignee_filter": false
}
"""

    user_prompt = f"Question: {question}"

    try:
        response = _get_client().chat.completions.create(
            model="gpt-4o-mini",  # Fast and cheap for parsing
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0.0,  # Deterministic
            response_format={"type": "json_object"}
        )

        result = json.loads(response.choices[0].message.content)

        # Ensure required fields exist
        return {
            'assignees': result.get('assignees', []),
            'technical_query': result.get('technical_query', question),
            'original_question': question,
            'has_assignee_filter': result.get('has_assignee_filter', len(result.get('assignees', [])) > 0)
        }

    except Exception as e:
        # Fallback: no assignee extraction
        return {
            'assignees': [],
            'technical_query': question,
            'original_question': question,
            'has_assignee_filter': False,
            'error': str(e)
        }


def parse_questions_with_assignees(
    key_items: Dict[str, List[str]]
) -> Tuple[Dict[str, List[str]], Dict[str, Dict[str, any]]]:
    """Parse all questions to extract assignee constraints.

    Args:
        key_items: Dictionary of {category: [questions]}

    Returns:
        Tuple of:
        - technical_queries: Dict[category, List[technical_query_strings]]
        - assignee_metadata: Dict[question_text, extraction_result]

    The technical_queries can be used for embedding/matching, while
    assignee_metadata tracks which assignees to filter by for each question.
    """
    technical_queries: Dict[str, List[str]] = {}
    assignee_metadata: Dict[str, Dict] = {}

    for category, questions in key_items.items():
        technical_queries[category] = []

        for question in questions:
            parsed = extract_assignees_from_question(question)

            # Store metadata indexed by original question
            assignee_metadata[question] = parsed

            # Use technical query for embedding
            technical_queries[category].append(parsed['technical_query'])

    return technical_queries, assignee_metadata


def get_assignee_filter_for_question(
    question: str,
    assignee_metadata: Dict[str, Dict]
) -> Optional[List[str]]:
    """Get the assignee filter for a specific question.

    Args:
        question: The original question text
        assignee_metadata: Metadata dict from parse_questions_with_assignees

    Returns:
        List of assignee names to filter by, or None if no filter should be applied
    """
    if question not in assignee_metadata:
        return None

    parsed = assignee_metadata[question]

    if not parsed.get('has_assignee_filter', False):
        return None

    assignees = parsed.get('assignees', [])
    return assignees if assignees else None
