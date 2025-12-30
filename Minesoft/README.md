# MineSoft API Development Resources

This folder contains essential resources for developers working with the MineSoft Origin API. These files have been extracted from the FRIX patent research agent project and provide production-ready code, documentation, and examples.

## Contents

### 1. **minesoft_client.py** - Production API Client
A fully-featured Python client for the MineSoft Origin API with enterprise-grade features:

**Features:**
- 11 API endpoints (search, patents, stats, lookups, corporate intelligence)
- Automatic retry with exponential backoff
- Rate limiting (5 requests/second)
- 15-minute response caching
- Query validation and sanitization
- Comprehensive error handling
- Support for both AI semantic search and Boolean keyword search

**Usage:**
```python
from minesoft_client import MinesoftClient

# Initialize
client = MinesoftClient(api_key="your_key_here")

# Search patents
results = client.search(
    query="electric vehicle battery",
    semantic=True,  # Use AI semantic search
    limit=100
)

# Get patent details
patent = client.get_patent("US-11234567-B2")

# Bulk retrieve patents (efficient)
patents = client.bulk_get_patents(["US-11234567-B2", "EP-3456789-A1"])

# Get portfolio statistics
stats = client.get_stats(
    query="assignee:(Tesla)",
    dimension="year"
)

# Corporate intelligence
variations = client.lookup(
    name="General Electric",
    lookup_type="assignee"
)

company_tree = client.get_company_subsidiaries(parent_company_id=12345)
```

**Key Methods:**
- `search()` - AI semantic or Boolean search
- `get_patent()` - Single patent retrieval
- `bulk_get_patents()` - Efficient batch retrieval (up to 100)
- `get_stats()` - Portfolio analytics by dimension
- `get_links()` - PDF and family tree URLs
- `lookup()` - Find name variations for assignees/inventors/agents/examiners
- `search_company_by_name()` - Corporate tree search
- `search_company_by_ticker()` - Quick ticker lookup
- `get_company_subsidiaries()` - Complete corporate family tree
- `get_last_modified()` - Database freshness check
- `query_updates()` - Monitor new filings

**Dependencies:**
- httpx
- python-dotenv
- rate_limiter.py (included)

---

### 2. **rate_limiter.py** - Rate Limiting Utility
Thread-safe rate limiter implementation used by the MineSoft client.

**Features:**
- Token bucket algorithm
- Thread-safe for concurrent requests
- Configurable requests per second
- Non-blocking operation

**Usage:**
```python
from rate_limiter import RateLimiter

limiter = RateLimiter(requests_per_second=5)
limiter.acquire()  # Blocks if rate limit exceeded
```

---

### 3. **test_minesoft_client.py** - Unit Test Examples
Comprehensive unit tests demonstrating:
- Client initialization patterns
- API call mocking
- Error handling
- Response parsing
- HTML stripping and data sanitization

**Usage:**
```bash
# Install pytest
pip install pytest pytest-mock

# Run tests
pytest test_minesoft_client.py -v
```

---

### 4. **docs-MineSoft/** - Official API Documentation
Complete MineSoft Origin API documentation including:

**Core Documentation:**
- `MineSoft-Search-Language.md` - Complete search syntax guide
  - AI Semantic Search (recommended)
  - Boolean keyword search operators
  - Field codes and modifiers
  - Advanced query patterns
  - Best practices and examples

- `MineSoft-API-Reference.md` - Full endpoint documentation
  - Request/response formats
  - Authentication
  - Rate limits
  - Error codes
  - Field reference

**Search Guides:**
- `AI-Search-Guide.md` - AI semantic search best practices
- `Boolean-Search-Guide.md` - Boolean query construction
- `Field-Codes-Reference.md` - Complete field code listing
- `Query-Examples.md` - 50+ real-world examples

**Advanced Features:**
- `Corporate-Intelligence.md` - Entity lookup and company trees
- `Citation-Analysis.md` - Forward/backward citation queries
- `Statistical-Analysis.md` - Portfolio analytics
- `Batch-Operations.md` - Bulk retrieval patterns

---

### 5. **MineSoft-Claude.md** - AI Agent Workspace Template
Pre-configured workspace template for AI coding assistants (Claude, GPT, etc.) working with MineSoft API projects.

**Contains:**
- MineSoft API overview and capabilities
- Search strategy guidance (AI vs Boolean)
- Common query patterns and examples
- Best practices for patent research
- Field code quick reference
- Corporate intelligence workflows
- Citation analysis patterns

**Usage:**
Copy this file to your project's `.claude` directory or workspace root to provide AI assistants with MineSoft-specific context.

---

### 6. **.env.example** - Environment Configuration Template
Template for setting up MineSoft API credentials.

**Setup:**
1. Copy to `.env` in your project root:
   ```bash
   cp .env.example .env
   ```

2. Add your MineSoft API key:
   ```
   MINESOFT_API_KEY=your_actual_key_here
   MINESOFT_BASE_URL=https://origin-api.minesoft.com/v1
   ```

3. Load in your code:
   ```python
   from dotenv import load_dotenv
   load_dotenv()
   ```

---

## Quick Start

### Minimal Setup (5 minutes)

1. **Install dependencies:**
   ```bash
   pip install httpx python-dotenv
   ```

2. **Set up environment:**
   ```bash
   cp .env.example .env
   # Edit .env and add your MINESOFT_API_KEY
   ```

3. **Basic usage:**
   ```python
   from minesoft_client import MinesoftClient

   client = MinesoftClient()
   results = client.search("smartphone camera", semantic=True, limit=10)

   for patent in results.get("patents", []):
       print(f"{patent['publication_number']}: {patent['title']}")
   ```

### Production Setup (15 minutes)

1. **Install all dependencies:**
   ```bash
   pip install httpx python-dotenv pytest pytest-mock
   ```

2. **Copy files to your project:**
   ```
   your_project/
   ├── .env                    # Copy from .env.example
   ├── utils/
   │   ├── minesoft_client.py  # Copy this
   │   └── rate_limiter.py     # Copy this
   └── tests/
       └── test_minesoft_client.py  # Copy this
   ```

3. **Run tests to verify:**
   ```bash
   pytest tests/test_minesoft_client.py -v
   ```

4. **Optional: Add AI assistant context:**
   ```bash
   cp MineSoft-Claude.md .claude/CLAUDE.md
   # or add to your project README
   ```

---

## API Key Acquisition

To use the MineSoft Origin API, you need an API key:

1. Contact MineSoft sales: https://www.minesoft.com/contact/
2. Request access to Origin API
3. They will provide your API key and base URL
4. Add to your `.env` file

**Note:** The API is a commercial product with usage-based pricing. Contact MineSoft for pricing information.

---

## Common Use Cases

### 1. Prior Art Search
```python
# AI semantic search (recommended)
results = client.search(
    query="autonomous vehicle lidar perception system",
    semantic=True,
    limit=100
)

# Boolean keyword search (precise control)
results = client.search(
    query="(autonomous OR self-driving) AND (lidar OR laser) AND (perception OR detection)",
    semantic=False,
    limit=100
)
```

### 2. Portfolio Analysis
```python
# Get company's patent counts by year
stats = client.get_stats(
    query="assignee:(Apple Inc)",
    dimension="year"
)

# Technology breakdown
tech_stats = client.get_stats(
    query="assignee:(Apple Inc)",
    dimension="ipc_class"
)
```

### 3. Corporate Intelligence
```python
# Find all name variations
variations = client.lookup(
    name="International Business Machines",
    lookup_type="assignee"
)

# Get subsidiary tree
tree = client.get_company_subsidiaries(parent_company_id=12345)
```

### 4. Citation Analysis
```python
# Get patent with citations
patent = client.get_patent("US-11234567-B2")
forward_cites = patent.get("forward_citations", [])
backward_cites = patent.get("backward_citations", [])

# Search cited patents
results = client.search(
    query=f"cited_by:US-11234567-B2",
    semantic=False
)
```

---

## Best Practices

### Search Strategy
1. **Start with AI semantic search** for exploratory research
2. **Use Boolean search** when you need precise control
3. **Combine both** for comprehensive coverage
4. **Iterate**: refine queries based on initial results

### Performance Optimization
1. **Use bulk_get_patents()** for multiple patents (up to 100 at once)
2. **Cache results** - the client includes 15-minute caching
3. **Respect rate limits** - 5 requests/second enforced automatically
4. **Batch operations** - group related queries together

### Error Handling
```python
from minesoft_client import MinesoftAPIError

try:
    results = client.search("your query")
except MinesoftAPIError as e:
    print(f"API Error: {e}")
    # Handle error (log, retry, fallback, etc.)
```

### Query Construction
- **AI Search**: Use natural language, be specific
  - Good: "lithium-ion battery separator materials with ceramic coating"
  - Bad: "batteries"

- **Boolean Search**: Use field codes and operators
  - Good: `(lithium AND (ion OR li-ion)) AND (battery OR cell) AND (separator OR membrane)`
  - Bad: `lithium ion battery separator`

See [docs-MineSoft/MineSoft-Search-Language.md](docs-MineSoft/MineSoft-Search-Language.md) for complete syntax guide.

---

## Troubleshooting

### Common Issues

**"MINESOFT_API_KEY not found"**
- Ensure `.env` file exists in project root
- Check that `MINESOFT_API_KEY=...` is set
- Verify `load_dotenv()` is called before creating client

**Rate limit errors**
- Client enforces 5 req/sec automatically
- If using multiple threads, share single client instance
- Consider adding delays for batch operations

**Empty search results**
- Check query syntax with `validate_query_syntax()` (see test examples)
- Try AI semantic search instead of Boolean
- Verify field codes are correct (see docs-MineSoft/Field-Codes-Reference.md)

**Slow performance**
- Use `bulk_get_patents()` instead of looping `get_patent()`
- Enable caching (on by default, 15 minutes)
- Reduce `limit` parameter for large searches

---

## Additional Resources

- **MineSoft Origin Documentation**: https://docs.minesoft.com/origin/
- **API Support**: support@minesoft.com
- **Rate Limits**: 5 requests/second (enforced client-side)
- **Database Coverage**: 140M+ patents from 100+ authorities
- **Update Frequency**: Weekly (check with `get_last_modified()`)

---

## License & Attribution

These files are extracted from the **FRIX** patent research agent project. When using these resources:

- The `minesoft_client.py` and `rate_limiter.py` are provided as-is for use with MineSoft API
- Modify and adapt as needed for your projects
- Retain attribution comments in source files
- MineSoft Origin API is a commercial product (separate license required)

---

## Support

For issues with these resources:
1. Check the documentation in `docs-MineSoft/`
2. Review test examples in `test_minesoft_client.py`
3. Consult MineSoft official documentation
4. Contact MineSoft support for API-specific issues

For questions about the FRIX project these files came from:
- GitHub: [Your repo link here]

---

**Last Updated:** November 2025
**MineSoft API Version:** v1
**Python Version:** 3.10+
