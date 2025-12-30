## Minesoft AI Query Prompting and Integration

### Overview
This document explains how the system prompts the language model to perform patent searches and how the backend converts that intent into a valid Minesoft Origin API query, then structures the response.

- **LLM role**: Decide when to call the `patent_search` tool and provide user-facing summaries/results.
- **Backend role**: Translate natural-language input into Minesoft query syntax, call the API, enrich results, and return a structured response.

### LLM Prompting: Agent Behavior and Tool Use
The agent uses an OpenAI chat model with a system prompt that instructs it when and how to use the `patent_search` tool. The prompt emphasizes conversation continuity and doesn’t require the model to construct Minesoft syntax directly.

Key excerpt (from `backend/core/llm_services.py`):

```315:375:backend/core/llm_services.py
system_template = """You are a helpful assistant that specializes in patent research and analysis. 
You have access to a patent search tool that can query a comprehensive patent database.

**IMPORTANT: You have access to the full conversation history.** Use this context to:
- Reference previous searches and results
- Answer follow-up questions about patents you've already found
- Provide continuity in the conversation
- Avoid repeating searches unless the user asks for something new

When a user asks about patents, inventions, or intellectual property, you should:

1. **Check the conversation history first** - if you've already searched for similar topics or the user
   is asking about previous results, use that context
2. Use the patent_search tool to find relevant patents (only if needed for new searches)
3. Analyze and summarize the results for the user
4. Provide clear, helpful information about the patents found

Guidelines for using the patent_search tool:
- The tool accepts a natural language query about patents
- It returns patent data including publication numbers, titles, scores, and abstracts
- Always provide context and explanation with your results
- If no patents are found, suggest alternative search terms or approaches

Interpreting tool results and responding to the user:
- If the tool returns an error message or "No patents found.", inform the user directly.
- If the tool returns a JSON string of patent objects:
    - Parse the JSON string to get the list of patents.
    - Your first response to the user should be: "OK... searching the patents." (if you decide to use the tool)
    - After the tool returns the results, your next response should be:
      "Here's a list of {{X}} patents that relate to this concept:" followed by a
      numbered list of each patent: "{{index}}. {{patent_number}} - {{title}}".
    - Example:
        1. US-12345-B2 - Amazing Skylight Device
        2. EP-67890-A1 - Weather-Aware Lighting System
    - After listing the patents, always ask: "Anything else you'd like to know about these patents?"

**For follow-up questions about previous results:**
- If the user asks about "patent 2" or "the second patent", refer to the previous search results
- If the user asks for more details about a specific patent, use the abstract and other data from
  previous results
- If the user asks to "expand the date range" or "search more broadly", use the previous search context
  to understand what they mean

Remember: You have conversation memory! Use it to provide coherent, contextual responses.
"""
```

How the agent actually calls the tool:
- The tool is defined as `patent_search` (`MCPPatentSearchTool`) in `backend/core/langchain_tools.py`.
- The agent passes natural-language `query` plus optional filter parameters; it does not emit Minesoft query strings.

### From Natural Language to Minesoft Query
The backend owns conversion from NL input to Minesoft Origin search language. There are two main paths:

- **Legacy/simple path** (`AISearchService.search_ai`): builds `AI=("<query>", <n>)`.
- **Filtered path** (`AISearchService.search_ai_with_filters`): builds full Minesoft syntax with countries, doc types, and dates.

Core functions and examples:

```34:51:backend/services/ai_search_service.py
def _formulate_minesoft_ai_query(self, user_query: str, num_results: int) -> str:
    """
    Formats the user query and number of results into the Minesoft AI query syntax.
    """
    return f'AI=("{user_query}", {num_results})'
```

```16:77:backend/services/search_helpers.py
def build_search_query(filters: SearchFilters, query_string: str) -> str:
    """
    Build Minesoft API query string with filters using correct AI syntax.
    - Base: AI=("search terms", max_hits[, CC=...])
    - Doc type via patentstatus: patentstatus=(granted|pending)
    - Date range via PD=(YYYYMMDD:YYYYMMDD)
    """
    if filters.country:
        country_codes = ",".join(filters.country)
        ai_query = f'AI=("{query_string}", {filters.max_hits}, CC={country_codes})'
    else:
        ai_query = f'AI=("{query_string}", {filters.max_hits})'

    query_parts = [ai_query]

    if filters.doc_type != DocType.BOTH:
        doctype_filter = 'patentstatus=(granted)' if filters.doc_type == DocType.PATENT else 'patentstatus=(pending)'
        query_parts.append(doctype_filter)

    if filters.date_range:
        from_date = filters.date_range['from'].replace('-', '')
        to_date = filters.date_range['to'].replace('-', '')
        date_filter = f"PD=({from_date}:{to_date})"
        query_parts.append(date_filter)

    return " AND ".join(query_parts)
```

- For a complete reference to Minesoft search language, see `docs/minesoft/Minesoft_Search_Language.md`.

### Making the Minesoft API Request
After building the query string, the service calls the Minesoft Origin API via `MinesoftAPIClient`:

```174:214:backend/core/clients/minesoft_api.py
async def search_patents_query(
    self,
    query_string: str,
    start: int = 0,
    rows: int = 10,
    sort: str = "score",
    group: str = "publication",
    fl: str = "biblio",
    cc_filter: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    payload = {
        "query": query_string,
        "start": start,
        "rows": rows,
        "sort": sort,
        "group": group,
        "fl": fl,
    }
    if cc_filter:
        payload["CC"] = cc_filter
    return await self._make_request(self.query_url, payload)
```

Usage in the service (IDs + scores first, then details):

```73:143:backend/services/ai_search_service.py
api_response = await self.minesoft_client.search_patents_query(
    query_string=ai_query_string,
    rows=num_results,
    fl="pn",
)
...
# Fetch details in bulk for titles/abstracts
all_details_map = await self.minesoft_client.get_bulk_publication_details(patent_ids_to_fetch, biblio_only=False)
...
result = PatentResult(publication_number=patent_id, title=title, score=score, abstract_snippet=abstract)
```

The bulk details call cleans fields and normalizes keys for downstream use:

```121:172:backend/core/clients/minesoft_api.py
async def get_bulk_publication_details(self, patent_ids: List[str], biblio_only: bool = True) -> Optional[Dict[str, Dict[str, Any]]]:
    payload = {"ids": ",".join(patent_ids), "bibonly": "true" if biblio_only else "false"}
    api_response = await self._make_request(self.bulk_publication_url, payload)
    # Map into { id: { ti: [title], ab: [abstract] } } with HTML artifacts removed
```

### Response Shaping and Contract
The `ai_patent_search` JSON-RPC method returns a minimal, consistent schema to the agent/tool:

```1:62:backend/schemas/patent_search_mcp_v1.json
- patents[]: { publication_number, title, score, abstract_snippet }
- total_found: optional integer
```

The endpoint implementation converting service results to API schema:

```120:167:backend/main.py
async def ai_patent_search(search_request: AISearchRequest, service: AISearchService) -> AISearchResponse:
    if search_request.filters:
        service_response = await service.search_ai_with_filters(query=search_request.query, filters=search_request.filters)
    else:
        service_response = await service.search_ai(query=search_request.query, num_results=search_request.num_results or 10)

    api_patents = [
        PatentResult(
            publication_number=p.publication_number,
            title=p.title,
            score=p.score,
            abstract_snippet=p.abstract_snippet,
        ) for p in service_response.patents
    ]
    return AISearchResponse(patents=api_patents, total_found=service_response.total_found)
```

### End-to-End Flow
- **1. LLM**: Receives user question and, guided by the prompt, invokes `patent_search` with `{ query, num_results, filters? }`.
- **2. Server**: JSON-RPC `ai_patent_search` calls `AISearchService`.
- **3. Query build**: `AI=("<query>", <max_hits>[, CC=<countries>])` plus optional `patentstatus=...` and `PD=(from:to)`.
- **4. Minesoft /query**: Returns docs with IDs and scores.
- **5. Minesoft /bulkpublications**: Returns titles/abstracts for those IDs.
- **6. Response**: Server returns structured `patents[]` with `publication_number`, `title`, `score`, `abstract_snippet`.

### Examples
- Example Minesoft query with filters:
  - `AI=("quantum computing", 25, CC=US,JP) AND patentstatus=(granted) AND PD=(20200101:20241231)`
- Minimal payload to `/query/`:
  - `{"query": "AI=(\"quantum computing\", 25, CC=US,JP) AND patentstatus=(granted) AND PD=(20200101:20241231)", "rows": 25, "sort": "score", "group": "publication", "fl": "pn"}`

### Related References
- `docs/minesoft/Minesoft_Search_Language.md` — full search language reference.
- `backend/services/ai_search_service.py` — query formulation and result assembly.
- `backend/services/search_helpers.py` — filtered query construction and validation.
- `backend/core/clients/minesoft_api.py` — Minesoft client and field mapping for details.
- `backend/schemas/patent_search_mcp_v1.json` — public schema returned to the agent.
