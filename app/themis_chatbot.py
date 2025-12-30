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
            _client = OpenAI()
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
        self.instructions = (
            "You are a patent analysis assistant for Themis landscape databases. "
            "Use tools to retrieve factual results, then summarize clearly. "
            "Always cite publication numbers when referencing patents. "
            "If results are empty, say so and suggest a follow-up query."
        )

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
                            "description": "Minimum bucket score threshold",
                            "default": 0.7,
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
                            "description": "Minimum bucket score threshold",
                            "default": 0.7,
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
                            "description": "Minimum bucket score if bucket_name is provided",
                            "default": 0.7,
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
        ]

    def query(
        self,
        user_input: str,
        conversation_history: Optional[List[Dict[str, str]]] = None,
        previous_response_id: Optional[str] = None,
        max_tool_rounds: int = 3,
    ) -> Dict[str, Any]:
        """Run a chatbot query and return response plus updated history."""
        history = list(conversation_history or [])
        history.append({"role": "user", "content": user_input})

        response = self._create_response(user_input, previous_response_id)
        tool_calls: List[Dict[str, Any]] = []
        rounds = 0

        while True:
            function_calls = self._extract_function_calls(response)
            if not function_calls or rounds >= max_tool_rounds:
                break

            tool_outputs = []
            for call in function_calls:
                args = self._parse_tool_args(call.arguments)
                output = self._dispatch_tool(call.name, args)
                tool_calls.append(
                    {
                        "name": call.name,
                        "arguments": args,
                        "output": output,
                    }
                )
                tool_outputs.append(
                    {
                        "type": "function_call_output",
                        "call_id": call.call_id,
                        "output": json.dumps(output, ensure_ascii=True),
                    }
                )

            response = self._create_response(tool_outputs, previous_response_id=response.id)
            rounds += 1

        assistant_text = self._extract_message_text(response)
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
        calls = []
        for item in response.output or []:
            if getattr(item, "type", "") == "function_call":
                calls.append(item)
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
        min_score = float(args.get("min_score", 0.7))
        leaders = self.themis_db.find_bucket_leaders(
            bucket_name=bucket_name,
            top_n=top_n,
            min_score=min_score,
        )

        return {
            "bucket_name": bucket_name,
            "min_score": min_score,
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
        min_bucket_score = float(args.get("min_bucket_score", 0.7))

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
        min_score = float(args.get("min_score", 0.7))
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
