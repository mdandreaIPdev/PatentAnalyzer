"""Reusable UI components for the Streamlit application."""

import streamlit as st
import pandas as pd
from typing import Optional, List
from pathlib import Path


def find_question_column(df: pd.DataFrame) -> Optional[str]:
    """Find the question column in a DataFrame using fuzzy matching.

    Args:
        df: DataFrame to search

    Returns:
        Column name if found, None otherwise
    """
    for col in df.columns:
        if 'question' in col.lower().strip():
            return col
    return None


def validate_questions_csv(df: pd.DataFrame) -> tuple[bool, str]:
    """Validate a questions CSV DataFrame.

    Args:
        df: DataFrame to validate

    Returns:
        Tuple of (is_valid, error_message)
    """
    # Check if has Question column (fuzzy matching)
    question_col = find_question_column(df)

    if question_col is None:
        return False, "Questions CSV must have a column containing 'question' in its name"

    # Check if questions are not empty
    if df[question_col].str.strip().eq('').all():
        return False, "Questions CSV contains no valid questions"

    return True, ""


def validate_patents_csv(df: pd.DataFrame, filename: str = "") -> tuple[bool, str]:
    """Validate a patents CSV DataFrame.

    Args:
        df: DataFrame to validate
        filename: Name of the file (for error messages)

    Returns:
        Tuple of (is_valid, error_message)
    """
    required_columns = [
        'Publication Number',
        'Title (Translated)(English)',
        'Abstract',
        'Claims',
        'Description'
    ]

    missing = [col for col in required_columns if col not in df.columns]

    if missing:
        file_ref = f" in '{filename}'" if filename else ""
        return False, f"Missing required columns{file_ref}: {', '.join(missing)}"

    # Check if has at least some data
    if len(df) == 0:
        return False, f"File '{filename}' is empty"

    return True, ""


def show_file_summary(questions_df: Optional[pd.DataFrame], patents_df: Optional[pd.DataFrame]):
    """Display a summary of uploaded files.

    Args:
        questions_df: Questions DataFrame (or None)
        patents_df: Patents DataFrame (or None)
    """
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Questions")
        if questions_df is not None:
            num_questions = len(questions_df)
            if 'Category' in questions_df.columns:
                num_categories = questions_df['Category'].nunique()
                st.success(f"✓ {num_questions} questions across {num_categories} categories")
            else:
                st.success(f"✓ {num_questions} questions")
        else:
            st.info("No questions file uploaded")

    with col2:
        st.subheader("Patents")
        if patents_df is not None:
            num_patents = len(patents_df)
            st.success(f"✓ {num_patents} patents loaded")
        else:
            st.info("No patent files uploaded")


def show_cost_estimate(num_patents: int, num_questions: int, chunks_per_patent: float = 3.0) -> dict:
    """Calculate and display estimated API cost.

    Args:
        num_patents: Number of patents
        num_questions: Number of questions
        chunks_per_patent: Average chunks per patent

    Returns:
        Dictionary with cost estimates
    """
    # Estimate embedding costs (text-embedding-3-large: $0.13 per 1M tokens)
    # Assume ~500 tokens per chunk on average
    total_chunks = num_patents * chunks_per_patent
    embedding_tokens = total_chunks * 500  # tokens per chunk
    embedding_cost = (embedding_tokens / 1_000_000) * 0.13

    # Estimate explanation costs (gpt-4o-mini: ~$0.15 per 1M input tokens, $0.60 per 1M output)
    # Assume 100 matches * (800 input tokens + 150 output tokens)
    explanation_input_tokens = 100 * 800
    explanation_output_tokens = 100 * 150
    explanation_cost = (explanation_input_tokens / 1_000_000) * 0.15 + (explanation_output_tokens / 1_000_000) * 0.60

    # Question embedding (small cost)
    question_embedding_tokens = num_questions * 100
    question_cost = (question_embedding_tokens / 1_000_000) * 0.13

    total_cost = embedding_cost + explanation_cost + question_cost

    return {
        'embedding_cost': embedding_cost,
        'explanation_cost': explanation_cost,
        'total_cost': total_cost,
        'estimated_time_minutes': max(3, num_patents / 500)  # Rough estimate
    }


def show_settings_summary(settings: dict):
    """Display a formatted summary of analysis settings.

    Args:
        settings: Dictionary of analysis settings
    """
    st.markdown("**Analysis Settings:**")

    col1, col2 = st.columns(2)

    with col1:
        st.metric("Similarity Threshold", f"{settings.get('similarity_threshold', 0.40):.2f}")
        st.metric("Top K Matches", settings.get('top_k', 100))

    with col2:
        unique_str = "Yes" if settings.get('enforce_unique', True) else "No"
        st.metric("Enforce Unique Patents", unique_str)

        assignee_str = "Enabled" if settings.get('enable_assignee_filtering', True) else "Disabled"
        st.metric("Assignee Filtering", assignee_str)


def show_progress_tracker(current_step: str, progress: float, step_details: str = ""):
    """Display analysis progress.

    Args:
        current_step: Name of current step
        progress: Progress percentage (0-1)
        step_details: Additional details about current step
    """
    st.markdown(f"### {current_step}")

    st.progress(progress)

    if step_details:
        st.caption(step_details)


def create_navigation_buttons(
    back_page: Optional[str] = None,
    next_page: Optional[str] = None,
    back_label: str = "← Back",
    next_label: str = "Next →",
    next_disabled: bool = False
):
    """Create standard navigation buttons.

    Args:
        back_page: Page to navigate to on back (None to hide button)
        next_page: Page to navigate to on next (None to hide button)
        back_label: Label for back button
        next_label: Label for next button
        next_disabled: Whether to disable next button
    """
    col1, col2, col3 = st.columns([1, 1, 1])

    with col1:
        if back_page:
            if st.button(back_label, use_container_width=True):
                st.switch_page(back_page)

    with col3:
        if next_page:
            if st.button(next_label, use_container_width=True, disabled=next_disabled):
                st.switch_page(next_page)


def show_error_with_recovery(error_msg: str, recovery_steps: List[str]):
    """Display an error message with recovery instructions.

    Args:
        error_msg: The error message
        recovery_steps: List of steps to recover from error
    """
    st.error(f"❌ {error_msg}")

    if recovery_steps:
        st.markdown("**How to fix:**")
        for i, step in enumerate(recovery_steps, 1):
            st.markdown(f"{i}. {step}")
