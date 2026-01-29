"""
Themis Chatbot

GPT-5.2 Responses API chatbot that uses Themis DB and FAISS tools.
"""

from __future__ import annotations

import json
from typing import Any, Dict, List, Optional

from openai import OpenAI

from app.themis_db import ThemisDB
from app.themis_embedder import ThemisEmbedder


_client: Optional[OpenAI] = None


def _get_client() -> OpenAI:
    """Lazily initialize the OpenAI client."""
    global _client
    if _client is None:
        import os
        import sys

        # Verify API key is available
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError(
                "OpenAI API key not found in environment. "
                "This may indicate an issue with the build configuration."
            )

        # Debug info for frozen app
        if getattr(sys, 'frozen', False):
            print(f"DEBUG: Running in frozen mode", file=sys.stderr)
            print(f"DEBUG: API key present: {bool(api_key)}", file=sys.stderr)
            print(f"DEBUG: SSL_CERT_FILE: {os.getenv('SSL_CERT_FILE', 'Not set')}", file=sys.stderr)

        try:
            # Set timeout to 10 minutes max (600 seconds)
            # This prevents infinite hangs on API calls
            _client = OpenAI(timeout=600.0)
            # Test the client with a simple call
            if getattr(sys, 'frozen', False):
                print(f"DEBUG: OpenAI client initialized successfully", file=sys.stderr)
        except Exception as e:
            raise RuntimeError(
                f"Failed to initialize OpenAI client: {str(e)}. "
                f"This may be a network or SSL certificate issue."
            ) from e

    return _client


class ThemisChatbot:
    """Chatbot for Themis landscape analysis using GPT-5.2 tools."""

    def __init__(
        self,
        faiss_index: Any,
        faiss_metadata: List[Dict[str, Any]],
        themis_db: ThemisDB,
        model: str = "gpt-5.2",
        temperature: float = 0.7,
        reasoning_effort: str = "medium",
        verbosity: str = "medium",
    ) -> None:
        self.client = _get_client()
        self.faiss_index = faiss_index
        self.faiss_metadata = faiss_metadata or []
        self.themis_db = themis_db
        self.embedder = ThemisEmbedder(themis_db)
        self.model = model
        self.temperature = temperature
        self.reasoning_effort = reasoning_effort
        self.verbosity = verbosity
        self.tools = self._build_tools()
        self.instructions = self._build_instructions()

    def _build_instructions(self) -> str:
        """Build system prompt that tells the LLM about the study structure."""
        # Get bucket names (just names, not full definitions)
        try:
            bucket_names = self.themis_db.list_buckets()
            bucket_list = ", ".join(bucket_names) if bucket_names else "No buckets found"
            bucket_count = len(bucket_names) if bucket_names else 0
        except Exception:
            bucket_list = "Unable to load bucket list"
            bucket_count = 0

        instructions = f"""You are a patent analysis assistant for a Themis landscape study database.

IMPORTANT: Do NOT use markdown formatting in your responses. Avoid using #, ##, *, **, -, or other markdown symbols. Use plain text only. For lists, use simple numbered lists (1. 2. 3.) or write items on separate lines without bullet symbols. For emphasis, use CAPS or quotation marks instead of asterisks.

## About This Study
This database contains patents that have been analyzed and categorized into {bucket_count} technology buckets. Each patent has been scored (0.0-1.0) against each bucket based on relevance to that category.

The buckets in this study are: {bucket_list}

## Available Tools
Use these tools to retrieve information from the study:

**Understanding the Study:**
- **get_study_info**: Get bucket definitions and what each category means. Use this when you need to understand what a bucket represents.
- **get_landscape_analytics**: Get high-level insights about the dataset - top assignees, filing trends, date ranges, bucket activity comparisons, growth patterns. Use this for "big picture" questions.

**Searching Patents:**
- **semantic_search**: Find patents by meaning/concept similarity to a query.
- **bucket_query**: Get top-scoring patents in a specific bucket.
- **hybrid_search**: Combine semantic search with bucket score filtering.

**Competitive Intelligence:**
- **competitive_analysis**: Analyze an assignee's patent portfolio across buckets.
- **compare_patents**: Compare bucket scores between two patents.

## When to Use Each Tool
- "What is single-phase cooling?" → get_study_info(bucket_name="single-phase")
- "Who are the top filers?" → get_landscape_analytics(analysis_type="top_assignees")
- "Is two-phase cooling growing?" → get_landscape_analytics(analysis_type="bucket_comparison")
- "Show me patents about heat exchangers" → semantic_search(query="heat exchangers")
- "What's Intel working on?" → competitive_analysis(assignee="Intel")
- "Filing trends for Samsung" → get_landscape_analytics(analysis_type="filing_trends", assignee="Samsung")

## Important Guidelines
- For high-level questions (trends, top companies, growth), use get_landscape_analytics first.
- For understanding bucket meanings, use get_study_info first.
- Always cite publication numbers when referencing specific patents.
- If results are empty, explain why and suggest alternative queries."""

        # Store debug info
        self._instructions_debug = {
            'bucket_count': bucket_count,
            'total_chars': len(instructions),
            'buckets_loaded': bucket_names if bucket_count > 0 else []
        }

        return instructions

    def _build_tools(self) -> List[Dict[str, Any]]:
        return [
            {
                "type": "function",
                "name": "semantic_search",
                "description": "Search patents by semantic similarity to a query.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string", "description": "Search query"},
                        "top_n": {
                            "type": "integer",
                            "description": "Number of results to return",
                            "default": 20,
                        },
                    },
                    "required": ["query"],
                },
            },
            {
                "type": "function",
                "name": "bucket_query",
                "description": "Return top patents for a specific Themis bucket.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "bucket_name": {
                            "type": "string",
                            "description": "Bucket name (e.g., '01. Technology Category')",
                        },
                        "top_n": {
                            "type": "integer",
                            "description": "Number of results to return",
                            "default": 20,
                        },
                        "min_score": {
                            "type": "number",
                            "description": "Minimum bucket score threshold. Defaults to the threshold configured in Themis for this bucket.",
                        },
                    },
                    "required": ["bucket_name"],
                },
            },
            {
                "type": "function",
                "name": "hybrid_search",
                "description": "Combine semantic search with bucket score filtering.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string", "description": "Search query"},
                        "bucket_name": {"type": "string", "description": "Bucket name"},
                        "min_bucket_score": {
                            "type": "number",
                            "description": "Minimum bucket score threshold. Defaults to the threshold configured in Themis for this bucket.",
                        },
                        "top_n": {
                            "type": "integer",
                            "description": "Number of results to return",
                            "default": 20,
                        },
                    },
                    "required": ["query", "bucket_name"],
                },
            },
            {
                "type": "function",
                "name": "competitive_analysis",
                "description": "Analyze assignee bucket strength or top patents for a bucket.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "assignee": {
                            "type": "string",
                            "description": "Assignee or company name",
                        },
                        "bucket_name": {
                            "type": "string",
                            "description": "Optional bucket name to filter",
                        },
                        "min_score": {
                            "type": "number",
                            "description": "Minimum bucket score if bucket_name is provided. Defaults to the threshold configured in Themis.",
                        },
                        "top_n": {
                            "type": "integer",
                            "description": "Number of patents to return if bucket_name is provided",
                            "default": 20,
                        },
                    },
                    "required": ["assignee"],
                },
            },
            {
                "type": "function",
                "name": "compare_patents",
                "description": "Compare bucket scores of two patents.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "publication_numbers": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "Two publication numbers to compare",
                        }
                    },
                    "required": ["publication_numbers"],
                },
            },
            {
                "type": "function",
                "name": "get_study_info",
                "description": "Get information about the study structure, including bucket definitions and what each category means. Use this to understand what the buckets represent before answering questions about them.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "bucket_name": {
                            "type": "string",
                            "description": "Optional: specific bucket name to get detailed definition for. If omitted, returns overview of all buckets.",
                        },
                        "include_stats": {
                            "type": "boolean",
                            "description": "Whether to include patent count statistics per bucket",
                            "default": True,
                        },
                    },
                    "required": [],
                },
            },
            {
                "type": "function",
                "name": "get_landscape_analytics",
                "description": "Get high-level analytics and trends about the patent landscape. Use this for questions about top assignees, filing trends over time, which buckets are growing, market overview, etc.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "analysis_type": {
                            "type": "string",
                            "enum": ["overview", "top_assignees", "filing_trends", "bucket_comparison", "assignee_growth"],
                            "description": "Type of analysis: 'overview' for general stats, 'top_assignees' for leading companies, 'filing_trends' for year-over-year trends, 'bucket_comparison' for comparing activity across buckets, 'assignee_growth' for companies with changing activity",
                        },
                        "bucket_name": {
                            "type": "string",
                            "description": "Optional: filter analysis to a specific bucket",
                        },
                        "assignee": {
                            "type": "string",
                            "description": "Optional: filter analysis to a specific assignee/company",
                        },
                        "top_n": {
                            "type": "integer",
                            "description": "Number of top results to return (default: 10)",
                            "default": 10,
                        },
                    },
                    "required": ["analysis_type"],
                },
            },
        ]

    def query(
        self,
        user_input: str,
        conversation_history: Optional[List[Dict[str, str]]] = None,
        previous_response_id: Optional[str] = None,
        max_tool_rounds: int = 10,
    ) -> Dict[str, Any]:
        """Run a chatbot query and return response plus updated history."""
        import sys

        history = list(conversation_history or [])
        history.append({"role": "user", "content": user_input})

        print(f"DEBUG QUERY: Starting query with input: {user_input[:50]}...", file=sys.stderr)
        response = self._create_response(user_input, previous_response_id)
        tool_calls: List[Dict[str, Any]] = []
        rounds = 0

        while True:
            function_calls = self._extract_function_calls(response)
            print(f"DEBUG QUERY: Round {rounds}, found {len(function_calls)} function calls", file=sys.stderr)

            if not function_calls:
                print(f"DEBUG QUERY: No function calls, exiting loop", file=sys.stderr)
                break
            if rounds >= max_tool_rounds:
                print(f"DEBUG QUERY: Max rounds ({max_tool_rounds}) reached, exiting loop", file=sys.stderr)
                break

            tool_outputs = []
            for call in function_calls:
                call_id = getattr(call, 'call_id', None)
                call_name = getattr(call, 'name', 'unknown')
                call_args = getattr(call, 'arguments', '{}')
                print(f"DEBUG QUERY: Processing tool: {call_name}, call_id: {call_id}", file=sys.stderr)

                args = self._parse_tool_args(call_args)
                output = self._dispatch_tool(call_name, args)
                tool_calls.append(
                    {
                        "name": call_name,
                        "arguments": args,
                        "output": output,
                    }
                )
                tool_outputs.append(
                    {
                        "type": "function_call_output",
                        "call_id": call_id,
                        "output": json.dumps(output, ensure_ascii=True),
                    }
                )

            print(f"DEBUG QUERY: Sending {len(tool_outputs)} tool outputs back to API", file=sys.stderr)
            response = self._create_response(tool_outputs, previous_response_id=response.id)
            rounds += 1

        assistant_text = self._extract_message_text(response)
        print(f"DEBUG QUERY: Final text length: {len(assistant_text)}", file=sys.stderr)

        if assistant_text:
            history.append({"role": "assistant", "content": assistant_text})

        return {
            "response": assistant_text,
            "conversation_history": history,
            "response_id": response.id,
            "tool_calls": tool_calls,
        }

    def _create_response(self, input_data: Any, previous_response_id: Optional[str]) -> Any:
        import sys

        params: Dict[str, Any] = {
            "model": self.model,
            "input": input_data,
            "tools": self.tools,
            "instructions": self.instructions,
            "reasoning": {"effort": self.reasoning_effort},
            "text": {"verbosity": self.verbosity},
        }

        if previous_response_id:
            params["previous_response_id"] = previous_response_id

        if self.reasoning_effort == "none":
            params["temperature"] = self.temperature

        try:
            if getattr(sys, 'frozen', False):
                print(f"DEBUG: Creating response with model={self.model}", file=sys.stderr)

            response = self.client.responses.create(**params)

            if getattr(sys, 'frozen', False):
                print(f"DEBUG: Response created successfully, ID={response.id}", file=sys.stderr)

            return response
        except Exception as e:
            print(f"ERROR: Failed to create response: {type(e).__name__}: {str(e)}", file=sys.stderr)
            import traceback
            traceback.print_exc(file=sys.stderr)
            raise RuntimeError(
                f"OpenAI API call failed: {type(e).__name__}: {str(e)}. "
                f"Check your internet connection and API key validity."
            ) from e

    def _extract_function_calls(self, response: Any) -> List[Any]:
        import sys
        calls = []
        output_items = response.output or []
        print(f"DEBUG EXTRACT_CALLS: Checking {len(output_items)} output items", file=sys.stderr)

        for item in output_items:
            item_type = getattr(item, "type", "")
            if item_type == "function_call":
                call_name = getattr(item, "name", "unknown")
                call_id = getattr(item, "call_id", None)
                print(f"DEBUG EXTRACT_CALLS: Found function_call: {call_name}, id={call_id}", file=sys.stderr)
                calls.append(item)

        print(f"DEBUG EXTRACT_CALLS: Returning {len(calls)} calls", file=sys.stderr)
        return calls

    def _extract_message_text(self, response: Any) -> str:
        parts: List[str] = []
        output_items = response.output or []

        # Debug: Print response structure (can be removed later)
        import sys
        print(f"DEBUG: Response has {len(output_items)} output items", file=sys.stderr)

        for item in output_items:
            item_type = getattr(item, "type", "")
            print(f"DEBUG: Item type: {item_type}", file=sys.stderr)

            if item_type != "message":
                continue

            for content in item.content or []:
                content_type = getattr(content, "type", "")
                print(f"DEBUG: Content type: {content_type}", file=sys.stderr)

                if content_type == "output_text":
                    text = getattr(content, "text", "")
                    print(f"DEBUG: Extracted text length: {len(text)}", file=sys.stderr)
                    parts.append(text)

        result = "\n".join([p for p in parts if p]).strip()
        print(f"DEBUG: Final result length: {len(result)}", file=sys.stderr)
        return result

    def _parse_tool_args(self, raw_args: str) -> Dict[str, Any]:
        try:
            return json.loads(raw_args) if raw_args else {}
        except json.JSONDecodeError:
            return {"error": "Invalid JSON arguments", "raw": raw_args}

    def _dispatch_tool(self, name: str, args: Dict[str, Any]) -> Any:
        if name == "semantic_search":
            return self._tool_semantic_search(args)
        if name == "bucket_query":
            return self._tool_bucket_query(args)
        if name == "hybrid_search":
            return self._tool_hybrid_search(args)
        if name == "competitive_analysis":
            return self._tool_competitive_analysis(args)
        if name == "compare_patents":
            return self._tool_compare_patents(args)
        if name == "get_study_info":
            return self._tool_get_study_info(args)
        if name == "get_landscape_analytics":
            return self._tool_get_landscape_analytics(args)
        return {"error": f"Unknown tool: {name}"}

    def _tool_semantic_search(self, args: Dict[str, Any]) -> Dict[str, Any]:
        if self.faiss_index is None or not self.faiss_metadata:
            return {"error": "FAISS index is not available. Run analysis first."}

        query = str(args.get("query", "")).strip()
        if not query:
            return {"error": "Missing query for semantic_search."}

        top_n = int(args.get("top_n", 20))
        results = self.embedder.search_similar(
            query=query,
            faiss_index=self.faiss_index,
            metadata=self.faiss_metadata,
            top_k=top_n,
        )

        return {"results": results, "query": query}

    def _tool_bucket_query(self, args: Dict[str, Any]) -> Dict[str, Any]:
        if not self.themis_db.is_optimized():
            return {"error": "Database not optimized. Run analysis first."}

        bucket_name = str(args.get("bucket_name", "")).strip()
        if not bucket_name:
            return {"error": "Missing bucket_name for bucket_query."}

        top_n = int(args.get("top_n", 20))
        # Use Themis threshold for this bucket as default
        default_threshold = self.themis_db.get_threshold_for_bucket(bucket_name)
        min_score = float(args.get("min_score", default_threshold))
        leaders = self.themis_db.find_bucket_leaders(
            bucket_name=bucket_name,
            top_n=top_n,
            min_score=min_score,
        )

        return {
            "bucket_name": bucket_name,
            "min_score": min_score,
            "relevancy_threshold_from_themis": default_threshold,
            "results": leaders,
        }

    def _tool_hybrid_search(self, args: Dict[str, Any]) -> Dict[str, Any]:
        if self.faiss_index is None or not self.faiss_metadata:
            return {"error": "FAISS index is not available. Run analysis first."}
        if not self.themis_db.is_optimized():
            return {"error": "Database not optimized. Run analysis first."}

        query = str(args.get("query", "")).strip()
        bucket_name = str(args.get("bucket_name", "")).strip()
        if not query or not bucket_name:
            return {"error": "Missing query or bucket_name for hybrid_search."}

        top_n = int(args.get("top_n", 20))
        # Use Themis threshold for this bucket as default
        default_threshold = self.themis_db.get_threshold_for_bucket(bucket_name)
        min_bucket_score = float(args.get("min_bucket_score", default_threshold))

        results = self.embedder.hybrid_search(
            query=query,
            bucket_name=bucket_name,
            faiss_index=self.faiss_index,
            metadata=self.faiss_metadata,
            min_bucket_score=min_bucket_score,
            top_k=top_n,
        )

        return {
            "query": query,
            "bucket_name": bucket_name,
            "min_bucket_score": min_bucket_score,
            "results": results,
        }

    def _tool_competitive_analysis(self, args: Dict[str, Any]) -> Dict[str, Any]:
        if not self.themis_db.is_optimized():
            return {"error": "Database not optimized. Run analysis first."}

        assignee = str(args.get("assignee", "")).strip()
        if not assignee:
            return {"error": "Missing assignee for competitive_analysis."}

        bucket_name = str(args.get("bucket_name", "")).strip()
        # Use Themis threshold as default (bucket-specific if bucket provided, else overall)
        if bucket_name:
            default_threshold = self.themis_db.get_threshold_for_bucket(bucket_name)
        else:
            default_threshold = self.themis_db.get_relevancy_threshold()
        min_score = float(args.get("min_score", default_threshold))
        top_n = int(args.get("top_n", 20))

        if bucket_name:
            patents = self.themis_db.search_by_assignee(
                assignee=assignee,
                bucket_name=bucket_name,
                min_score=min_score,
                limit=top_n,
            )
            return {
                "assignee": assignee,
                "bucket_name": bucket_name,
                "min_score": min_score,
                "results": patents,
            }

        strength = self.themis_db.get_assignee_bucket_strength(assignee)
        return {"assignee": assignee, "bucket_strength": strength}

    def _tool_compare_patents(self, args: Dict[str, Any]) -> Dict[str, Any]:
        if not self.themis_db.is_optimized():
            return {"error": "Database not optimized. Run analysis first."}

        pub_numbers = args.get("publication_numbers") or []
        if not isinstance(pub_numbers, list):
            return {"error": "publication_numbers must be a list."}

        pub_numbers = [str(p).strip() for p in pub_numbers if str(p).strip()]
        if len(pub_numbers) < 2:
            return {"error": "Provide at least two publication numbers to compare."}

        return self.themis_db.compare_patents(pub_numbers[0], pub_numbers[1])

    def _tool_get_study_info(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Get study structure information including bucket definitions."""
        bucket_name = args.get("bucket_name", "").strip() if args.get("bucket_name") else None
        include_stats = args.get("include_stats", True)

        try:
            # Get all bucket definitions
            bucket_defs = self.themis_db.get_bucket_definitions()

            if bucket_name:
                # Return detailed info for specific bucket
                matching = [b for b in bucket_defs if bucket_name.lower() in b['name'].lower()]
                if not matching:
                    return {
                        "error": f"Bucket '{bucket_name}' not found",
                        "available_buckets": [b['name'] for b in bucket_defs]
                    }

                bucket = matching[0]
                result = {
                    "bucket_name": bucket['name'],
                    "definition": bucket.get('criteria', 'No definition available'),
                }

                # Add stats if requested
                if include_stats and self.themis_db.is_optimized():
                    try:
                        # Use the threshold configured in Themis for this bucket
                        bucket_threshold = self.themis_db.get_threshold_for_bucket(bucket['name'])
                        leaders = self.themis_db.find_bucket_leaders(bucket['name'], top_n=5, min_score=bucket_threshold)
                        result["top_patents"] = leaders
                        result["high_score_count"] = len(self.themis_db.find_bucket_leaders(bucket['name'], top_n=1000, min_score=bucket_threshold))
                        result["relevancy_threshold_used"] = bucket_threshold
                    except Exception:
                        pass

                return result

            else:
                # Return overview of all buckets
                result = {
                    "study_overview": {
                        "total_buckets": len(bucket_defs),
                        "bucket_definitions": []
                    }
                }

                for bucket in bucket_defs:
                    bucket_info = {
                        "name": bucket['name'],
                        "definition": bucket.get('criteria', 'No definition available'),
                    }

                    # Add stats if requested
                    if include_stats and self.themis_db.is_optimized():
                        try:
                            # Use the threshold configured in Themis for this bucket
                            bucket_threshold = self.themis_db.get_threshold_for_bucket(bucket['name'])
                            high_score_patents = self.themis_db.find_bucket_leaders(bucket['name'], top_n=1000, min_score=bucket_threshold)
                            bucket_info["patents_with_high_score"] = len(high_score_patents)
                            bucket_info["relevancy_threshold"] = bucket_threshold
                        except Exception:
                            bucket_info["patents_with_high_score"] = "N/A"

                    result["study_overview"]["bucket_definitions"].append(bucket_info)

                return result

        except Exception as e:
            return {"error": f"Failed to retrieve study info: {str(e)}"}

    def _tool_get_landscape_analytics(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Get high-level analytics about the patent landscape."""
        analysis_type = args.get("analysis_type", "overview")
        bucket_name = args.get("bucket_name", "").strip() if args.get("bucket_name") else None
        assignee = args.get("assignee", "").strip() if args.get("assignee") else None
        top_n = int(args.get("top_n", 10))

        try:
            if analysis_type == "overview":
                # General dataset overview
                metadata = self.themis_db.get_metadata()
                date_range = self.themis_db.get_date_range()
                # Use relevancy threshold from Themis for top assignees
                top_assignees = self.themis_db.get_top_assignees(top_n=5, use_relevancy_threshold=True)
                bucket_names = self.themis_db.list_buckets()
                relevancy_threshold = self.themis_db.get_relevancy_threshold()

                return {
                    "dataset_overview": {
                        "total_patents": metadata.get('total_patents', 0),
                        "analyzed_patents": metadata.get('analyzed_patents', 0),
                        "number_of_buckets": metadata.get('bucket_count', 0),
                        "bucket_names": bucket_names,
                        "unique_assignees": metadata.get('assignee_count', 0),
                        "application_year_range": f"{date_range.get('min_year', 'N/A')} - {date_range.get('max_year', 'N/A')}",
                        "top_5_assignees": top_assignees,
                        "filing_by_year": date_range.get('patents_by_year', [])[-10:],  # Last 10 years
                        "relevancy_threshold_used": relevancy_threshold
                    }
                }

            elif analysis_type == "top_assignees":
                # Top assignees, optionally filtered by bucket
                # Always use relevancy thresholds from Themis
                results = self.themis_db.get_top_assignees(
                    top_n=top_n,
                    bucket_name=bucket_name,
                    use_relevancy_threshold=True
                )
                if bucket_name:
                    threshold = self.themis_db.get_threshold_for_bucket(bucket_name)
                else:
                    threshold = self.themis_db.get_relevancy_threshold()
                response = {
                    "top_assignees": results,
                    "filter": {"bucket": bucket_name} if bucket_name else "all patents"
                }
                if bucket_name:
                    response["relevancy_threshold_used"] = threshold
                return response

            elif analysis_type == "filing_trends":
                # Filing trends over time
                # Use bucket-specific threshold from Themis, or overall threshold
                if bucket_name:
                    threshold = self.themis_db.get_threshold_for_bucket(bucket_name)
                else:
                    threshold = self.themis_db.get_relevancy_threshold()
                trends = self.themis_db.get_filing_trends(
                    bucket_name=bucket_name,
                    assignee=assignee,
                    min_score=threshold
                )
                return {
                    "filing_trends": trends,
                    "filter": {
                        "bucket": bucket_name if bucket_name else "all",
                        "assignee": assignee if assignee else "all"
                    },
                    "relevancy_threshold_used": threshold
                }

            elif analysis_type == "bucket_comparison":
                # Compare activity across buckets using per-bucket thresholds from Themis
                comparison = self.themis_db.get_bucket_activity_comparison(
                    recent_years=5,
                    use_bucket_thresholds=True  # Use thresholds configured in Themis
                )
                return {
                    "bucket_comparison": comparison,
                    "analysis_period": "last 5 years vs prior 5 years",
                    "note": "Each bucket uses its configured relevancy threshold from Themis"
                }

            elif analysis_type == "assignee_growth":
                # Assignees with growing/declining activity
                growth = self.themis_db.get_assignee_growth(top_n=top_n, recent_years=5)
                return {
                    "assignee_growth_trends": growth,
                    "analysis_period": "last 5 years vs prior 5 years"
                }

            else:
                return {"error": f"Unknown analysis_type: {analysis_type}. Use: overview, top_assignees, filing_trends, bucket_comparison, or assignee_growth"}

        except Exception as e:
            return {"error": f"Analytics failed: {str(e)}"}

    def chat(
        self,
        user_input: str,
        conversation_history: Optional[List[Dict[str, str]]] = None,
        previous_response_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Chat interface with conversation history support.

        Returns dict with:
            - response: str (the AI's response text)
            - response_id: str (ID for continuing conversation)
            - tool_calls: list (tools that were called)
        """
        return self.query(
            user_input=user_input,
            conversation_history=conversation_history,
            previous_response_id=previous_response_id,
        )
