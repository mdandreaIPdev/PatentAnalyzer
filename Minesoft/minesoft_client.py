"""
Minesoft Origin API Client
Wrapper for interacting with the Minesoft Origin API for patent data retrieval.
"""

import os
import re
import time
from typing import Dict, List, Optional, Any, Callable, Union
import httpx
from pydantic import BaseModel
from src.utils.minesoft_logger import get_minesoft_logger
from src.utils.minesoft_query_validator import MinesoftQueryValidator, QueryValidationError
from src.utils.rate_limiter import RateLimiter, RateLimitError, retry_with_backoff

# Type alias for progress callbacks
ProgressCallback = Callable[[int, int, str], None]  # (current, total, status)


class PatentDocument(BaseModel):
    """Structured patent document data"""
    # Core identification
    id: str
    title: str
    abstract: str
    full_text: Optional[str] = None
    publication_number: str
    score: Optional[float] = None

    # Patent content
    claims: Optional[List[str]] = None
    description: Optional[str] = None
    descriptions: Optional[List[str]] = None
    citations: Optional[List[str]] = None
    backward_citations: Optional[List[Dict[str, Any]]] = None
    forward_citations: Optional[List[Dict[str, Any]]] = None
    non_patent_literature: Optional[List[Dict[str, Any]]] = None

    # Bibliographic metadata
    country: Optional[str] = None
    language: Optional[str] = None
    assignee: Optional[str] = None
    assignees: Optional[List[str]] = None
    assignees_full: Optional[List[Dict[str, Any]]] = None
    applicants: Optional[List[Dict[str, Any]]] = None
    ultimate_owner: Optional[List[str]] = None
    inventors: Optional[List[str]] = None
    inventors_full: Optional[List[Dict[str, Any]]] = None
    agents: Optional[List[Dict[str, Any]]] = None
    examiners: Optional[List[Dict[str, Any]]] = None
    publication_date: Optional[str] = None
    application_date: Optional[str] = None
    application_number: Optional[str] = None
    original_application_number: Optional[str] = None
    kind_code: Optional[str] = None
    entity_status: Optional[str] = None

    # Classification data
    technology_fields: Optional[List[str]] = None
    technology_sector: Optional[List[str]] = None
    classifications: Optional[Dict[str, Any]] = None

    # Claims and structure
    claims_count: Optional[int] = None
    independent_claims_count: Optional[int] = None

    # Patent family
    patent_family: Optional[str] = None
    simple_family: Optional[str] = None
    extended_family: Optional[str] = None
    family_data: Optional[Dict[str, Any]] = None
    priorities: Optional[List[Dict[str, str]]] = None

    # Legal status and lifecycle
    legal_statuses: Optional[List[Dict[str, Any]]] = None
    patent_statuses: Optional[Dict[str, str]] = None

    # Patent term and expiry
    unadjusted_expiry_date: Optional[str] = None
    adjusted_expiry_date: Optional[str] = None
    expected_expiry_date: Optional[str] = None
    expiry_explanation: Optional[Dict[str, Any]] = None
    has_terminal_disclaimer: Optional[bool] = None
    has_regulatory_extension: Optional[bool] = None

    # Document type flags
    document_description: Optional[str] = None
    patent_type: Optional[str] = None
    is_granted: Optional[bool] = None
    is_pending: Optional[bool] = None
    is_utility_model: Optional[bool] = None
    is_design: Optional[bool] = None
    is_plant: Optional[bool] = None

    # US-specific data
    us_application_status: Optional[str] = None
    us_application_status_date: Optional[str] = None
    us_art_unit: Optional[str] = None
    us_assignments: Optional[List[Dict[str, Any]]] = None
    us_transaction_history: Optional[List[Dict[str, Any]]] = None

    # Drawings and figures
    drawings: Optional[List[Dict[str, Any]]] = None

    # Chemical entities (for chemistry/pharma patents)
    chemicals: Optional[Dict[str, Any]] = None


class PatentSearchResult(BaseModel):
    """Search result container"""
    patents: List[PatentDocument]
    total_results: int
    search_query: str
    search_time: float


class StatsBucket(BaseModel):
    """Stats bucket for dimension grouping"""
    val: Union[str, int]  # Support both string and int values (API returns int for years)
    count: int
    sub_buckets: Optional[Dict[str, Any]] = None


class StatsResult(BaseModel):
    """Stats call result"""
    count: int
    dimension1_name: str
    dimension1_buckets: List[StatsBucket]
    dimension2_name: Optional[str] = None


class LastModifiedResult(BaseModel):
    """Last modified call result"""
    last_created_load_id: str
    last_modified_load_id: str


class QueryUpdateResult(BaseModel):
    """Query update call result"""
    num_found: int
    cursor: Optional[str] = None
    max_score: Optional[float] = None
    num_found_exact: Optional[bool] = None
    docs: List[Dict[str, str]]


class PatentLinks(BaseModel):
    """Patent links result"""
    id: str
    pdf_url: Optional[str] = None
    family_tree_url: Optional[str] = None


class LookupResult(BaseModel):
    """Lookup endpoint result - entity name variations with counts"""
    entity_counts: Dict[str, int]  # Maps entity name to patent count
    total_unique_names: int
    field: str  # 'assignee', 'inventor', 'agent', or 'examiner'


class CompanyInfo(BaseModel):
    """Corporate tree company information"""
    name: str
    id: int
    ultimate_owner_id: int
    parent_id: int
    country: Optional[str] = None
    status: Optional[str] = None
    category_name: Optional[str] = None
    type: Optional[str] = None
    address: Optional[str] = None
    provider_names: Optional[List[str]] = None
    is_ultimate_owner: bool = False
    child_count: int = 0
    ultimate_owner_number: Optional[int] = None
    parent_ids: Optional[List[str]] = None
    hierarchy_ids: Optional[List[str]] = None
    business_unit: Optional[str] = None


class CorporateTreeResult(BaseModel):
    """Corporate tree search result"""
    companies: List[CompanyInfo]
    total_found: int


class MinesoftAPIError(Exception):
    """Custom exception for Minesoft API errors"""
    pass


class Cache:
    """Simple in-memory cache with TTL"""
    def __init__(self, ttl_minutes: int = 30):
        self._cache: Dict[str, tuple[Any, float]] = {}
        self.ttl = ttl_minutes * 60  # Convert to seconds

    def set(self, key: str, value: Any) -> None:
        expires = time.time() + self.ttl
        self._cache[key] = (value, expires)

    def get(self, key: str) -> Optional[Any]:
        if key not in self._cache:
            return None

        value, expires = self._cache[key]
        if time.time() > expires:
            del self._cache[key]
            return None

        return value

    def clear(self) -> None:
        self._cache.clear()


class MinesoftClient:
    """
    Client for interacting with the Minesoft Origin API.

    Provides methods for searching patents, retrieving full patent data,
    and accessing citation information.
    """

    # API Guardrail Thresholds
    WARN_THRESHOLD = 1000      # Warn if >1K results
    STATS_THRESHOLD = 5000     # Strongly suggest stats endpoint if >5K
    BIBLIO_THRESHOLD = 10000   # Force biblio-only if >10K
    HARD_LIMIT = 25000         # Never fetch full text >25K

    def __init__(
        self,
        api_key: Optional[str] = None,
        query_url: Optional[str] = None,
        publication_url: Optional[str] = None,
        bulk_publication_url: Optional[str] = None,
        stats_url: Optional[str] = None,
        lastmodified_url: Optional[str] = None,
        queryupdate_url: Optional[str] = None,
        getlinks_url: Optional[str] = None,
        cache_ttl_minutes: int = 30
    ):
        """
        Initialize Minesoft API client.

        Args:
            api_key: Minesoft API key (defaults to MINESOFT_API_KEY env var)
            query_url: Query endpoint URL
            publication_url: Publication endpoint URL
            bulk_publication_url: Bulk publication endpoint URL
            stats_url: Stats endpoint URL
            lastmodified_url: Last modified endpoint URL
            queryupdate_url: Query update endpoint URL
            getlinks_url: Get links endpoint URL
            cache_ttl_minutes: Cache TTL in minutes
        """
        self.api_key = api_key or os.getenv("MINESOFT_API_KEY")
        if not self.api_key:
            raise MinesoftAPIError("MINESOFT_API_KEY not provided or found in environment")

        base_url = "https://origin-api.minesoft.com"

        # All API endpoints use /v1/ prefix
        self.query_url = query_url or os.getenv("MINESOFT_QUERY_URL", f"{base_url}/v1/query/")
        self.publication_url = publication_url or os.getenv("MINESOFT_PUBLICATION_URL", f"{base_url}/v1/publication/")
        self.bulk_publication_url = bulk_publication_url or os.getenv("MINESOFT_BULK_PUBLICATION_URL", f"{base_url}/v1/bulkpublications/")
        self.stats_url = stats_url or os.getenv("MINESOFT_STATS_URL", f"{base_url}/v1/stats/")
        self.lastmodified_url = lastmodified_url or os.getenv("MINESOFT_LASTMODIFIED_URL", f"{base_url}/v1/lastmodified/")
        self.queryupdate_url = queryupdate_url or os.getenv("MINESOFT_QUERYUPDATE_URL", f"{base_url}/v1/queryupdate/")
        self.getlinks_url = getlinks_url or os.getenv("MINESOFT_GETLINKS_URL", f"{base_url}/v1/getlinks/")
        self.lookup_url = os.getenv("MINESOFT_LOOKUP_URL", f"{base_url}/v1/lookup/")
        self.corporatetree_name_url = os.getenv("MINESOFT_CORPORATETREE_NAME_URL", f"{base_url}/v1/corporatetree/name/")
        self.corporatetree_ticker_url = os.getenv("MINESOFT_CORPORATETREE_TICKER_URL", f"{base_url}/v1/corporatetree/ticker/")
        self.corporatetree_subsidiaries_url = os.getenv("MINESOFT_CORPORATETREE_SUBSIDIARIES_URL", f"{base_url}/v1/corporatetree/subsidiaries/")

        self.search_cache = Cache(cache_ttl_minutes)
        self.full_text_cache = Cache(cache_ttl_minutes)
        self.stats_cache = Cache(cache_ttl_minutes)

        # HTTP client with timeout
        self.client = httpx.Client(timeout=30.0)

        # Rate limiter (100 requests per minute with 10% buffer)
        self.rate_limiter = RateLimiter(max_requests=100, time_window=60.0, buffer_percent=0.1)

    def __del__(self):
        """Clean up HTTP client"""
        if hasattr(self, 'client'):
            self.client.close()

    def _strip_html(self, html: Optional[str]) -> str:
        """
        Remove HTML tags and decode entities from text.

        Args:
            html: HTML string to clean

        Returns:
            Cleaned text string
        """
        if not html:
            return ""

        # Remove HTML tags
        text = re.sub(r'<[^>]*>', '', html)

        # Decode common HTML entities
        entities = {
            '&amp;': '&',
            '&lt;': '<',
            '&gt;': '>',
            '&quot;': '"',
            '&#39;': "'",
            '&nbsp;': ' '
        }
        for entity, char in entities.items():
            text = text.replace(entity, char)

        # Decode numeric entities
        text = re.sub(r'&#(\d+);', lambda m: chr(int(m.group(1))), text)
        text = re.sub(r'&#x([a-fA-F0-9]+);', lambda m: chr(int(m.group(1), 16)), text)

        # Clean up whitespace
        text = re.sub(r'\s+', ' ', text)
        text = re.sub(r'\n\s*\n', '\n', text)
        text = text.strip()

        return text

    def _strip_html_array(self, items: Optional[List[str]]) -> List[str]:
        """Strip HTML from array of strings"""
        if not items:
            return []
        return [self._strip_html(item) for item in items]

    def _format_date(self, date_val: Optional[Any]) -> Optional[str]:
        """
        Format date from Minesoft format (YYYYMMDD integer) to ISO format.

        Args:
            date_val: Date value (integer or string)

        Returns:
            Formatted date string (YYYY-MM-DD) or None
        """
        if not date_val:
            return None

        date_str = str(date_val)
        if len(date_str) != 8:
            return date_str

        year = date_str[0:4]
        month = date_str[4:6]
        day = date_str[6:8]
        return f"{year}-{month}-{day}"

    @retry_with_backoff(max_retries=5, initial_delay=1.0, max_delay=32.0)
    def _make_request(self, url: str, data: Dict[str, str]) -> Dict[str, Any]:
        """
        Make authenticated request to Minesoft API with rate limiting and retry.

        Args:
            url: API endpoint URL
            data: Form data to send

        Returns:
            JSON response data

        Raises:
            MinesoftAPIError: If request fails
            RateLimitError: If rate limit exceeded and retries exhausted
        """
        # Get logger instance
        api_logger = get_minesoft_logger()

        # Acquire rate limit token before making request
        self.rate_limiter.acquire()

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/x-www-form-urlencoded"
        }

        # Log request
        api_logger.log_request(url, data, headers)

        start_time = time.time()
        try:
            response = self.client.post(url, data=data, headers=headers)
            elapsed_ms = (time.time() - start_time) * 1000

            # Check for rate limit errors (429 OR 401 with rate limit message)
            is_rate_limit_error = False
            if response.status_code == 429:
                is_rate_limit_error = True
            elif response.status_code == 401:
                # Check if the 401 is actually a rate limit error
                try:
                    response_json = response.json()
                    if "rate limit" in str(response_json.get("message", "")).lower():
                        is_rate_limit_error = True
                except:
                    pass  # Not JSON or no message field

            if is_rate_limit_error:
                error_msg = f"Rate limit exceeded: {response.text}"
                api_logger.log_error(url, RateLimitError(error_msg), response.status_code, response.text, data)
                raise RateLimitError(error_msg)

            # Other error codes
            if response.status_code >= 500:
                error = MinesoftAPIError("Minesoft API temporarily unavailable.")
                api_logger.log_error(url, error, response.status_code, response.text, data)
                raise error
            elif response.status_code == 401:
                # Non-rate-limit 401 = invalid credentials
                error = MinesoftAPIError("Invalid Minesoft API credentials.")
                api_logger.log_error(url, error, response.status_code, response.text, data)
                raise error
            elif response.status_code != 200:
                error = MinesoftAPIError(
                    f"Minesoft API error: {response.status_code} - {response.text}"
                )
                api_logger.log_error(url, error, response.status_code, response.text, data)
                raise error

            # Parse response
            try:
                response_data = response.json()
            except Exception as json_error:
                # Sometimes the API returns HTML error pages with 200 status
                # Log the raw response text for debugging
                api_logger.log_error(url, json_error, response.status_code, response.text[:500], data)
                raise MinesoftAPIError(
                    f"Invalid JSON response from Minesoft API (status {response.status_code}). "
                    f"Response preview: {response.text[:200]}"
                )

            # Log successful response
            api_logger.log_response(url, response.status_code, response_data, elapsed_ms)

            return response_data

        except httpx.TimeoutException:
            elapsed_ms = (time.time() - start_time) * 1000
            error = MinesoftAPIError("Request timed out")
            api_logger.log_error(url, error, None, None, data)
            raise error
        except httpx.RequestError as e:
            elapsed_ms = (time.time() - start_time) * 1000
            error = MinesoftAPIError(f"Request error: {str(e)}")
            api_logger.log_error(url, error, None, str(e), data)
            raise error
        except (MinesoftAPIError, RateLimitError):
            # Already logged above, re-raise for retry logic
            raise
        except Exception as e:
            # Catch any other exceptions (like JSON decode errors)
            elapsed_ms = (time.time() - start_time) * 1000
            api_logger.log_error(url, e, response.status_code if 'response' in locals() else None, None, data)
            raise

    def _get_result_count(self, query: str) -> int:
        """
        Fast count-only query (no data transfer).

        Args:
            query: Validated search query

        Returns:
            Number of results for the query
        """
        form_data = {
            "query": query,
            "rows": "0",  # Just get count, no documents
            "fl": "pn"
        }
        data = self._make_request(self.query_url, form_data)
        return data.get("numFound", 0)

    def _estimate_time(self, count: int, get_full_text: bool) -> int:
        """
        Estimate completion time in seconds.

        Args:
            count: Number of results to fetch
            get_full_text: Whether full text will be fetched

        Returns:
            Estimated time in seconds
        """
        if not get_full_text:
            return 2  # One quick call for biblio/IDs

        # Full text: batches of 100 at rate limit of 100/min
        batches = (count // 100) + 1
        seconds = batches * 0.6  # ~100 requests/min
        return int(seconds)

    def search_patents(
        self,
        query: str,
        max_results: int = 25,
        offset: int = 0,
        get_full_text: bool = True,
        fetch_all: bool = False,
        force_full_text: bool = False,
        suggest_stats: bool = True,
        progress_callback: Optional[ProgressCallback] = None
    ) -> PatentSearchResult:
        """
        Search for patents using Minesoft API with optional auto-pagination and intelligent guardrails.

        Args:
            query: Search query (in Minesoft AI format)
            max_results: Maximum number of results to return (default: 25)
            offset: Starting offset for pagination (default: 0)
            get_full_text: Whether to fetch full patent text (default: True)
            fetch_all: Auto-paginate to retrieve all results (default: False)
                      When True, ignores max_results and fetches everything
            force_full_text: Override safety limits to force full text (not recommended)
            suggest_stats: Enable stats endpoint suggestions for large queries (default: True)
            progress_callback: Optional callback for progress updates (current, total, status)

        Returns:
            PatentSearchResult with matching patents

        Raises:
            MinesoftAPIError: If search fails or result set too large for full text
            QueryValidationError: If query has invalid syntax

        Performance Notes:
            - Patent IDs only: Can fetch up to 50,000 results efficiently
            - Bibliographic data: Fetches 200 results per API call
            - Full text: Fetches 100 results per bulk API call
            - Use fetch_all=True for large result sets (respects rate limits)

        Guardrails:
            - >1K results: Warning with time estimate
            - >5K results: Suggest get_stats() endpoint, auto-switch to biblio mode
            - >10K results: Force biblio-only mode (unless force_full_text=True)
            - >25K results: Error with stats recommendation (unless force_full_text=True)
        """
        import logging
        logger = logging.getLogger(__name__)
        api_logger = get_minesoft_logger()
        start_time = time.time()

        # Validate and fix query before processing
        try:
            validated_query = MinesoftQueryValidator.validate_query(query, auto_fix=True)
        except QueryValidationError as e:
            api_logger.logger.error(f"Query validation failed: {e}")
            raise MinesoftAPIError(f"Invalid query syntax: {e}")

        # Apply guardrails for fetch_all mode
        if fetch_all:
            # Get result count first (fast query, rows=0)
            count = self._get_result_count(validated_query)

            # Apply thresholds in priority order (check strictest first)
            # Priority: HARD_LIMIT > BIBLIO_THRESHOLD > STATS_THRESHOLD > WARN_THRESHOLD

            # 1. HARD_LIMIT: Error if too large and full text requested (unless forced)
            if count > self.HARD_LIMIT and get_full_text and not force_full_text:
                raise MinesoftAPIError(
                    f"🚫 Cannot fetch full text for {count:,} patents (hard limit: {self.HARD_LIMIT:,}).\n\n"
                    f"📊 For large-scale analysis, use get_stats() instead:\n\n"
                    f"   stats = client.get_stats(\n"
                    f"       query='{query[:50]}...',\n"
                    f"       dimension1='publicationyear',  # Or: cpc4, country, assignees_name_probable\n"
                    f"       limit1=20\n"
                    f"   )\n\n"
                    f"Alternative options:\n"
                    f"1. Use get_full_text=False (biblio + IDs only, very fast)\n"
                    f"2. Add filters to reduce result count (dates, CPC, assignees)\n"
                    f"3. Get sample + stats: max_results=100 + get_stats() for overview\n"
                    f"4. Use force_full_text=True (will take ~{self._estimate_time(count, True)//60} minutes!)"
                )

            # 2. BIBLIO_THRESHOLD: Force biblio mode (unless forced)
            elif count > self.BIBLIO_THRESHOLD and get_full_text and not force_full_text:
                logger.warning(
                    f"🛑 Result set too large ({count:,} patents). "
                    f"Auto-switching to biblio-only mode for safety. "
                    f"Use force_full_text=True to override (not recommended)."
                )
                get_full_text = False

            # 3. STATS_THRESHOLD: Suggest stats endpoint and switch to biblio (unless forced or stats disabled)
            elif count > self.STATS_THRESHOLD and get_full_text and suggest_stats and not force_full_text:
                logger.warning(
                    f"⚠️ Large dataset: {count:,} patents detected.\n\n"
                    f"💡 RECOMMENDATION: Use get_stats() for statistical analysis instead:\n"
                    f"   - Filing trends: dimension1='publicationyear'\n"
                    f"   - Technology breakdown: dimension1='cpc4'\n"
                    f"   - Geographic distribution: dimension1='country'\n"
                    f"   - Top assignees: dimension1='assignees_name_probable'\n"
                    f"   - Grant rate: Compare granted vs pending\n\n"
                    f"Stats endpoint is 100x faster (1 API call vs {count//100:,}+) and perfect for portfolio analysis.\n"
                    f"Switching to biblio-only mode for now..."
                )
                get_full_text = False

            # 4. WARN_THRESHOLD: Just warn with time estimate
            elif count > self.WARN_THRESHOLD:
                est_time = self._estimate_time(count, get_full_text)
                logger.warning(
                    f"⏱️ Large result set: {count:,} patents. "
                    f"Estimated time: ~{est_time}s ({est_time//60}m {est_time%60}s)"
                )

        # Handle fetch_all mode - retrieve ALL results with pagination
        if fetch_all:
            return self._search_patents_paginated(
                validated_query,
                get_full_text=get_full_text,
                start_offset=offset,
                progress_callback=progress_callback
            )

        # Single page mode (original behavior)
        cache_key = f"{validated_query}|{max_results}|{offset}|{get_full_text}"

        # Check cache
        cached = self.search_cache.get(cache_key)
        if cached:
            api_logger.log_cache_hit(f"search: {cache_key[:100]}")
            return cached

        api_logger.log_cache_miss(f"search: {cache_key[:100]}")

        # Determine optimal strategy based on what we need
        # Strategy 1: Just IDs - can get up to 50,000 efficiently
        # Strategy 2: Biblio data - 200 per call
        # Strategy 3: Full text - need to fetch in batches of 100

        if not get_full_text:
            # Bibliographic or ID-only mode - efficient!
            form_data = {
                "query": validated_query,
                "start": str(offset),
                "rows": str(min(max_results, 200)),  # API limit for biblio
                "sort": "score",
                "group": "publication",
                "fl": "biblio" if get_full_text is False else "pn"
            }
        else:
            # Full text mode - get IDs first, then bulk fetch
            form_data = {
                "query": validated_query,
                "start": str(offset),
                "rows": str(max_results),
                "sort": "score",
                "group": "publication",
                "fl": "pn"  # Just IDs for now
            }

        # Execute search
        data = self._make_request(self.query_url, form_data)

        if "docs" not in data:
            raise MinesoftAPIError("Invalid response format from Minesoft API")

        # Create initial patent documents
        patents = [
            PatentDocument(
                id=doc["id"],
                title="",
                abstract="",
                publication_number=doc["id"],
                score=doc.get("score")
            )
            for doc in data["docs"]
        ]

        # Get full text if requested
        if get_full_text and patents:
            patent_ids = [p.id for p in patents]
            full_text_data = self._bulk_get_publications(patent_ids)

            # Merge data
            for patent in patents:
                if patent.id in full_text_data:
                    full_patent = full_text_data[patent.id]
                    for field, value in full_patent.model_dump(exclude={'score'}).items():
                        if value is not None:
                            setattr(patent, field, value)

        result = PatentSearchResult(
            patents=patents,
            total_results=data.get("numFound", len(patents)),
            search_query=query,
            search_time=time.time() - start_time
        )

        # Cache result
        self.search_cache.set(cache_key, result)

        return result

    def _search_patents_paginated(
        self,
        query: str,
        get_full_text: bool = True,
        start_offset: int = 0,
        progress_callback: Optional[ProgressCallback] = None
    ) -> PatentSearchResult:
        """
        Retrieve all search results with automatic pagination.

        Uses optimal strategy based on data needs:
        - IDs only: Single call for up to 50,000 results
        - Full text: Paginate IDs, then bulk fetch in batches of 100

        Args:
            query: Validated search query
            get_full_text: Whether to fetch full patent text
            start_offset: Starting offset (for resuming pagination)
            progress_callback: Optional callback for progress updates

        Returns:
            PatentSearchResult with all matching patents
        """
        import logging
        logger = logging.getLogger(__name__)
        get_minesoft_logger()

        start_time = time.time()
        all_patents = []

        # Step 1: Get ALL patent IDs efficiently (up to 50K in one call!)
        logger.info(f"Fetching all patent IDs for query: {query[:100]}")

        form_data = {
            "query": query,
            "start": str(start_offset),
            "rows": "50000",  # Maximum allowed for ID-only queries
            "sort": "score",
            "group": "publication",
            "fl": "pn"  # IDs only - super efficient
        }

        data = self._make_request(self.query_url, form_data)

        if "docs" not in data:
            raise MinesoftAPIError("Invalid response format from Minesoft API")

        total_found = data.get("numFound", 0)
        patent_ids = [doc["id"] for doc in data["docs"]]
        scores = {doc["id"]: doc.get("score", 0) for doc in data["docs"]}

        logger.info(f"Found {total_found} total results, retrieved {len(patent_ids)} IDs")

        # Check if we need more pages (rare - only if >50K results)
        if total_found > len(patent_ids) and len(patent_ids) == 50000:
            logger.warning(f"Query has {total_found} results but API limit is 50,000. Retrieving first 50K.")

        # Step 2: Fetch full data if requested
        if not get_full_text or not patent_ids:
            # Just return IDs with scores
            all_patents = [
                PatentDocument(
                    id=pid,
                    title="",
                    abstract="",
                    publication_number=pid,
                    score=scores.get(pid)
                )
                for pid in patent_ids
            ]
        else:
            # Bulk fetch full text in batches of 100
            logger.info(f"Fetching full text for {len(patent_ids)} patents (batches of 100)")

            full_text_data = self._bulk_get_publications(patent_ids, progress_callback=progress_callback)

            # Create patent documents with full data
            for patent_id in patent_ids:
                if patent_id in full_text_data:
                    patent = full_text_data[patent_id]
                    # Preserve search score
                    patent.score = scores.get(patent_id)
                    all_patents.append(patent)
                else:
                    # Fallback for missing data
                    all_patents.append(PatentDocument(
                        id=patent_id,
                        title="",
                        abstract="",
                        publication_number=patent_id,
                        score=scores.get(patent_id)
                    ))

        result = PatentSearchResult(
            patents=all_patents,
            total_results=total_found,
            search_query=query,
            search_time=time.time() - start_time
        )

        logger.info(
            f"Pagination complete: {len(all_patents)} patents retrieved in {result.search_time:.2f}s"
        )

        return result

    def get_patent_details(self, patent_id: str, biblio_only: bool = False) -> Optional[PatentDocument]:
        """
        Get full details for a single patent.

        Args:
            patent_id: Patent publication number
            biblio_only: If True, only return bibliographic data (faster, cheaper)
                        If False, return full document including claims and descriptions

        Returns:
            PatentDocument with full details or None if not found
        """
        api_logger = get_minesoft_logger()

        # Check cache
        cached = self.full_text_cache.get(patent_id)
        if cached:
            api_logger.log_cache_hit(f"patent: {patent_id}")
            return cached

        api_logger.log_cache_miss(f"patent: {patent_id}")

        # Fetch from API
        form_data = {"id": patent_id}

        # Set bibonly parameter to match API expectations
        # Use "false" (not "no") to get full text - matches curl example
        if biblio_only:
            form_data["bibonly"] = "true"
        else:
            form_data["bibonly"] = "false"

        try:
            data = self._make_request(self.publication_url, form_data)
            patent = self._parse_publication_response(patent_id, data)

            # Cache result
            self.full_text_cache.set(patent_id, patent)

            return patent

        except MinesoftAPIError as e:
            # Log the error for debugging (using logging module instead of print)
            import logging
            logger = logging.getLogger(__name__)

            # Only log at DEBUG level - this is often expected (e.g., restricted patents)
            logger.debug(f"Failed to fetch full text for patent {patent_id}: {e}")

            # Return None - caller should handle gracefully
            return None

    def _bulk_get_publications(
        self,
        patent_ids: List[str],
        progress_callback: Optional[ProgressCallback] = None
    ) -> Dict[str, PatentDocument]:
        """
        Fetch multiple patents efficiently using bulk endpoint.

        Args:
            patent_ids: List of patent publication numbers
            progress_callback: Optional callback for progress updates

        Returns:
            Dictionary mapping patent IDs to PatentDocument objects
        """
        import logging
        logger = logging.getLogger(__name__)

        results = {}
        uncached_ids = []

        # Check cache first
        for patent_id in patent_ids:
            cached = self.full_text_cache.get(patent_id)
            if cached:
                results[patent_id] = cached
            else:
                uncached_ids.append(patent_id)

        if not uncached_ids:
            return results

        # Use bulk endpoint in batches of 100 (API limit)
        batch_size = 100
        total_batches = (len(uncached_ids) + batch_size - 1) // batch_size

        for i in range(0, len(uncached_ids), batch_size):
            batch = uncached_ids[i:i + batch_size]
            batch_num = (i // batch_size) + 1

            # Call progress callback if provided
            if progress_callback:
                progress_callback(
                    batch_num,
                    total_batches,
                    f"Fetching batch {batch_num}/{total_batches} ({len(batch)} patents)"
                )

            try:
                # Use the public bulk_get_publications method
                batch_patents = self.bulk_get_publications(batch, biblio_only=False)

                # Convert list to dict
                for patent in batch_patents:
                    results[patent.id] = patent

            except (MinesoftAPIError, RateLimitError) as e:
                # If bulk request fails, log and create placeholder documents
                logger.warning(f"Bulk fetch failed for batch of {len(batch)} patents: {e}")

                # Create placeholder documents for failed batch
                for patent_id in batch:
                    if patent_id not in results:
                        results[patent_id] = PatentDocument(
                            id=patent_id,
                            title="",
                            abstract="",
                            publication_number=patent_id
                        )

        return results

    def _parse_publication_response(self, patent_id: str, data: Dict[str, Any]) -> PatentDocument:
        """
        Parse publication API response into PatentDocument.

        Args:
            patent_id: Patent ID
            data: Raw API response data

        Returns:
            Parsed PatentDocument
        """
        # Extract claims
        claims = data.get("claims") or data.get("firstclaims") or []
        cleaned_claims = self._strip_html_array(claims)

        # Extract descriptions
        descriptions = data.get("descriptions")
        cleaned_descriptions = self._strip_html_array(descriptions) if descriptions else None
        description = (
            "\n\n".join(cleaned_descriptions) if cleaned_descriptions
            else self._strip_html(data.get("description"))
        )

        # Build full text
        full_text = self._extract_full_text(data)

        # Extract assignees and inventors
        assignees_data = data.get("assignees", [])
        assignees = [a.get("name") for a in assignees_data if a.get("name")]

        inventors_data = data.get("inventors", [])
        inventors = [i.get("name") for i in inventors_data if i.get("name")]

        # Extract agents (patent attorneys/agents)
        agents_data = data.get("agents", [])
        agents = agents_data if agents_data else None

        # Extract examiners
        examiners_data = data.get("examiners", [])
        examiners = examiners_data if examiners_data else None

        # Extract priorities
        priorities_data = data.get("priorities", [])
        priorities = [
            {"number": p.get("value", ""), "date": p.get("date", "")}
            for p in priorities_data
        ] if priorities_data else None

        return PatentDocument(
            # Core identification
            id=patent_id,
            title=self._strip_html(data.get("titles", [""])[0] if data.get("titles") else ""),
            abstract=self._strip_html(data.get("abstracts", [""])[0] if data.get("abstracts") else ""),
            full_text=full_text,
            publication_number=data.get("publicationnumber", patent_id),

            # Patent content
            claims=cleaned_claims,
            description=description,
            descriptions=cleaned_descriptions,
            citations=data.get("citations"),
            backward_citations=data.get("backwardcitations"),
            forward_citations=data.get("forwardcitations"),
            non_patent_literature=data.get("nonpatentliterature"),

            # Bibliographic metadata
            country=data.get("country"),
            language=data.get("lang"),
            assignee=assignees[0] if assignees else None,
            assignees=assignees if assignees else None,
            assignees_full=assignees_data if assignees_data else None,
            applicants=data.get("applicants"),
            ultimate_owner=data.get("ultimate_owner"),
            inventors=inventors if inventors else None,
            inventors_full=inventors_data if inventors_data else None,
            agents=agents,
            examiners=examiners,
            publication_date=self._format_date(data.get("publicationdate")),
            application_date=self._format_date(data.get("applicationdate")),
            application_number=data.get("applicationnumber"),
            original_application_number=data.get("originalapplicationnumber"),
            kind_code=data.get("kindcode"),
            entity_status=data.get("entitystatus"),

            # Classification data
            technology_fields=data.get("ipctechnologyfield"),
            technology_sector=data.get("ipctechnologysector"),
            classifications=data.get("classifications"),

            # Claims and structure
            claims_count=data.get("claimscount"),
            independent_claims_count=data.get("independentclaimscount"),

            # Patent family
            patent_family=data.get("docdbfamilyid"),
            simple_family=data.get("simplefamily"),
            extended_family=data.get("extendedfamily"),
            family_data=data.get("familydata"),
            priorities=priorities,

            # Legal status and lifecycle
            legal_statuses=data.get("legalstatuses"),
            patent_statuses=data.get("patentstatuses"),

            # Patent term and expiry
            unadjusted_expiry_date=self._format_date(data.get("unadjustedexpirydate")),
            adjusted_expiry_date=self._format_date(data.get("adjustedexpirydate")),
            expected_expiry_date=self._format_date(data.get("expectedexpirydate")),
            expiry_explanation=data.get("expectedexpiryexplanation"),
            has_terminal_disclaimer=data.get("hasterminaldisclaimer"),
            has_regulatory_extension=data.get("hasregulatoryextension"),

            # Document type flags
            document_description=data.get("docdesc"),
            patent_type=data.get("type"),
            is_granted=data.get("grant"),
            is_pending=data.get("pending"),
            is_utility_model=data.get("utilitymodel"),
            is_design=data.get("design"),
            is_plant=data.get("plant"),

            # US-specific data
            us_application_status=data.get("usapplicationstatus"),
            us_application_status_date=self._format_date(data.get("usapplicationstatusdate")),
            us_art_unit=data.get("usartunit"),
            us_assignments=data.get("usassignments"),
            us_transaction_history=data.get("ustransactionhistory"),

            # Drawings and figures
            drawings=data.get("drawings"),

            # Chemical entities
            chemicals=data.get("chemicals")
        )

    def _extract_full_text(self, data: Dict[str, Any]) -> str:
        """
        Extract and combine all text content from patent data.

        Args:
            data: Raw API response data

        Returns:
            Combined full text string
        """
        parts = []

        # Metadata header
        if data.get("publicationnumber"):
            parts.append(f"Patent Number: {data['publicationnumber']}")

        assignees = data.get("assignees", [])
        if assignees and assignees[0].get("name"):
            parts.append(f"Assignee: {assignees[0]['name']}")

        inventors = data.get("inventors", [])
        if inventors:
            inventor_names = [i.get("name", "") for i in inventors if i.get("name")]
            if inventor_names:
                parts.append(f"Inventors: {', '.join(inventor_names)}")

        if data.get("publicationdate"):
            parts.append(f"Publication Date: {self._format_date(data['publicationdate'])}")

        tech_fields = data.get("ipctechnologyfield")
        if tech_fields:
            parts.append(f"Technology Fields: {', '.join(tech_fields)}")

        # Content sections
        titles = data.get("titles")
        if titles and titles[0]:
            parts.append(f"\nTitle: {self._strip_html(titles[0])}")

        abstracts = data.get("abstracts")
        if abstracts and abstracts[0]:
            parts.append(f"\nAbstract: {self._strip_html(abstracts[0])}")

        description = data.get("description")
        if description:
            parts.append(f"\nDescription: {self._strip_html(description)}")

        firstclaims = data.get("firstclaims")
        if firstclaims and firstclaims[0]:
            parts.append(f"\nPrimary Claim: {self._strip_html(firstclaims[0])}")

        claims_count = data.get("claimscount")
        if claims_count:
            ind_count = data.get("independentclaimscount", 0)
            parts.append(f"\nTotal Claims: {claims_count} ({ind_count} independent)")

        return "\n".join(parts)

    def clear_caches(self) -> None:
        """Clear all caches"""
        self.search_cache.clear()
        self.full_text_cache.clear()
        self.stats_cache.clear()

    def bulk_get_publications(
        self,
        patent_ids: List[str],
        biblio_only: bool = False
    ) -> List[PatentDocument]:
        """
        Retrieve multiple patents in a single API call (up to 100).

        Args:
            patent_ids: List of patent IDs (max 100)
            biblio_only: If True, only return bibliographic data (no full text)

        Returns:
            List of PatentDocument objects

        Raises:
            MinesoftAPIError: If request fails or too many IDs provided
        """
        if len(patent_ids) > 100:
            raise MinesoftAPIError("Maximum 100 patent IDs allowed per bulk request")

        if not patent_ids:
            return []

        # Check cache first
        results = []
        uncached_ids = []

        for patent_id in patent_ids:
            cached = self.full_text_cache.get(patent_id)
            if cached:
                results.append(cached)
            else:
                uncached_ids.append(patent_id)

        if not uncached_ids:
            return results

        # Prepare request
        form_data = {
            "ids": ",".join(uncached_ids)  # Note: 'ids' not 'id' for bulk endpoint
        }
        if biblio_only:
            form_data["bibonly"] = "yes"  # Note: 'bibonly' not 'biblio'

        # Execute request
        data = self._make_request(self.bulk_publication_url, form_data)

        # Parse response - bulk endpoint may return array directly or wrapped in "publications"
        publications = data if isinstance(data, list) else data.get("publications", [])

        for pub_data in publications:
            patent_id = pub_data.get("id", "")
            if patent_id:
                patent = self._parse_publication_response(patent_id, pub_data)
                results.append(patent)
                # Cache result
                self.full_text_cache.set(patent_id, patent)

        return results

    # Valid dimension fields for stats API (f1/f2 parameters)
    # Based on Minesoft API documentation
    VALID_STATS_DIMENSIONS = {
        # Assignee/Owner fields
        "assignees_name_probable",      # Normalized assignee names (RECOMMENDED)
        "assignees_name_original",      # Original assignee names as filed
        "ultimate_owner",               # Ultimate parent company
        "ultimate_owner_number",        # Ultimate owner numeric ID

        # People fields
        "inventors_name_standard",      # Inventor names
        "agents_name",                  # Patent attorney/agent names

        # Legal status
        "grant",                        # Grant status (granted vs pending)
        "deadalive",                    # Legal status (dead vs alive)
        "patentstatus",                 # Detailed patent status
        "type",                         # Document type (A, B, etc.)

        # Geographic fields
        "country",                      # Publication country

        # Classification fields
        "ipcrfirstchar",                # IPC first character
        "ipcfirst3chars",               # IPC first 3 characters
        "ipcfirst4chars",               # IPC first 4 characters
        "ipcrstringbeforeslash",        # IPC string before slash
        "ipcrvalues",                   # IPC values
        "cpcfirstchar",                 # CPC first character
        "cpcfirst3chars",               # CPC first 3 characters
        "cpcfirst4chars",               # CPC first 4 characters
        "cpcstringbeforeslash",         # CPC string before slash
        "cpcvalues",                    # CPC values
        "ipctechnologyfield",           # IPC technology field

        # Date fields
        "applicationyear",              # Application year
        "earliestpriorityyear",         # Earliest priority year
        "publicationyear",              # Publication year
        "expectedexpiryyear",           # Expected expiry year

        # Citation fields
        "forwardcitations",             # Number of forward citations
        "backwardcitations",            # Number of backward citations
    }

    def get_stats(
        self,
        query: str,
        group: str = "publication",
        dimension1: str = "country",
        limit1: int = 10,
        dimension2: Optional[str] = None,
        limit2: Optional[int] = None
    ) -> StatsResult:
        """
        Get statistical breakdown of search results by dimensions.

        Args:
            query: Search query in Minesoft format
            group: Grouping mode ("publication", "simple", or "extended")
            dimension1: First dimension to group by (f1 parameter)
                       MUST be one of VALID_STATS_DIMENSIONS
                       Common values:
                       - "assignees_name_probable" (RECOMMENDED for company analysis)
                       - "country" (geographic distribution)
                       - "publicationyear" (filing trends)
                       - "ipctechnologyfield" (technology breakdown)
            limit1: Number of buckets for dimension1
            dimension2: Optional second dimension to group by (f2 parameter)
                       MUST be one of VALID_STATS_DIMENSIONS
            limit2: Optional number of buckets for dimension2

        Returns:
            StatsResult with statistical breakdown

        Raises:
            MinesoftAPIError: If request fails or invalid dimension specified
            QueryValidationError: If query has invalid syntax

        Example:
            # Get top assignees with publication year breakdown
            stats = client.get_stats(
                query="TA=(artificial intelligence)",
                group="publication",
                dimension1="assignees_name_probable",
                limit1=10,
                dimension2="publicationyear",
                limit2=5
            )
        """
        # Validate dimension fields
        api_logger = get_minesoft_logger()

        if dimension1 not in self.VALID_STATS_DIMENSIONS:
            error_msg = (
                f"Invalid dimension1 '{dimension1}'. Must be one of: "
                f"{', '.join(sorted(self.VALID_STATS_DIMENSIONS))}"
            )
            api_logger.logger.error(error_msg)

            # Suggest closest match
            if "assignee" in dimension1.lower():
                suggestion = "Did you mean 'assignees_name_probable' (recommended) or 'assignees_name_original'?"
            elif "inventor" in dimension1.lower():
                suggestion = "Did you mean 'inventors_name_standard'?"
            elif "year" in dimension1.lower():
                suggestion = "Did you mean 'publicationyear', 'applicationyear', or 'earliestpriorityyear'?"
            else:
                suggestion = "See VALID_STATS_DIMENSIONS for all options."

            raise MinesoftAPIError(f"{error_msg}\n{suggestion}")

        if dimension2 and dimension2 not in self.VALID_STATS_DIMENSIONS:
            error_msg = (
                f"Invalid dimension2 '{dimension2}'. Must be one of: "
                f"{', '.join(sorted(self.VALID_STATS_DIMENSIONS))}"
            )
            api_logger.logger.error(error_msg)
            raise MinesoftAPIError(error_msg)

        # Validate and fix query before processing
        try:
            validated_query = MinesoftQueryValidator.validate_query(query, auto_fix=True)
        except QueryValidationError as e:
            api_logger.logger.error(f"Query validation failed: {e}")
            raise MinesoftAPIError(f"Invalid query syntax: {e}")

        # Build cache key
        cache_key = f"stats|{validated_query}|{group}|{dimension1}|{limit1}|{dimension2}|{limit2}"
        cached = self.stats_cache.get(cache_key)
        if cached:
            return cached

        # Prepare request
        form_data = {
            "query": validated_query,
            "group": group,
            "f1": dimension1,
            "limit1": str(limit1)
        }

        if dimension2:
            form_data["f2"] = dimension2
            form_data["limit2"] = str(limit2 or 10)

        # Execute request
        data = self._make_request(self.stats_url, form_data)

        # Parse response
        count = data.get("count", 0)

        # Extract dimension1 buckets
        dim1_data = data.get(dimension1, {})
        dim1_buckets = []

        for bucket_data in dim1_data.get("buckets", []):
            bucket = StatsBucket(
                val=bucket_data.get("val", ""),
                count=bucket_data.get("count", 0)
            )

            # Extract dimension2 buckets if present
            if dimension2:
                dim2_key = f"{dimension2}"
                if dim2_key in bucket_data:
                    bucket.sub_buckets = {
                        "dimension": dimension2,
                        "buckets": bucket_data[dim2_key].get("buckets", [])
                    }

            dim1_buckets.append(bucket)

        result = StatsResult(
            count=count,
            dimension1_name=dimension1,
            dimension1_buckets=dim1_buckets,
            dimension2_name=dimension2
        )

        # Cache result
        self.stats_cache.set(cache_key, result)

        return result

    def get_last_modified(self) -> LastModifiedResult:
        """
        Get the most recent load IDs for created and modified records.

        Returns:
            LastModifiedResult with load IDs

        Raises:
            MinesoftAPIError: If request fails
        """
        # Execute request (no parameters needed)
        data = self._make_request(self.lastmodified_url, {})

        return LastModifiedResult(
            last_created_load_id=data.get("LastCreatedLoadID", ""),
            last_modified_load_id=data.get("LastModifiedLoadID", "")
        )

    def query_update(
        self,
        query: str,
        from_date_indexed: str,
        rows: int = 100,
        sort: str = "score",
        cursor: Optional[str] = None
    ) -> QueryUpdateResult:
        """
        Get patents matching query that were added/modified after a specific date.

        Args:
            query: Search query in Minesoft format
            from_date_indexed: Date in YYYY-MM-DD format (records modified after this date)
            rows: Number of results to return (max 50,000)
            sort: Sort method (e.g., "score", "publicationdate")
            cursor: Cursor for pagination (from previous response)

        Returns:
            QueryUpdateResult with matching patent IDs

        Raises:
            MinesoftAPIError: If request fails
        """
        if rows > 50000:
            raise MinesoftAPIError("Maximum 50,000 rows allowed per request")

        # Prepare request
        form_data = {
            "query": query,
            "fromdateindexed": from_date_indexed,
            "rows": str(rows),
            "sort": sort
        }

        if cursor:
            form_data["cursor"] = cursor
        else:
            form_data["cursor"] = ""

        # Execute request
        data = self._make_request(self.queryupdate_url, form_data)

        return QueryUpdateResult(
            num_found=data.get("numFound", 0),
            cursor=data.get("cursor"),
            max_score=data.get("maxScore"),
            num_found_exact=data.get("numFoundExact"),
            docs=data.get("docs", [])
        )

    def get_links(self, patent_id: str) -> PatentLinks:
        """
        Get links to family tree and PDF for a patent.

        Args:
            patent_id: Patent ID

        Returns:
            PatentLinks with URLs

        Raises:
            MinesoftAPIError: If request fails
        """
        # Prepare request
        form_data = {"id": patent_id}

        # Execute request
        data = self._make_request(self.getlinks_url, form_data)

        return PatentLinks(
            id=data.get("id", patent_id),
            pdf_url=data.get("PdfURL"),
            family_tree_url=data.get("FamilytreeURL")
        )

    def lookup(
        self,
        name: str,
        field: str = "assignee",
        rows: int = 20,
        advanced: bool = False
    ) -> LookupResult:
        """
        Look up entity name variations and counts.

        Useful for finding all variations of a company, inventor, agent, or examiner name
        to ensure you're capturing all relevant patents.

        Args:
            name: Entity name to look up (e.g., "Microsoft", "John Smith")
            field: Field type - 'assignee', 'inventor', 'agent', or 'examiner'
            rows: Maximum number of variations to return (default: 20)
            advanced: Use advanced search mode (default: False)

        Returns:
            LookupResult with entity name variations and counts

        Raises:
            MinesoftAPIError: If request fails or invalid field type
        """
        valid_fields = ["assignee", "inventor", "agent", "examiner"]
        if field not in valid_fields:
            raise MinesoftAPIError(
                f"Invalid field type: {field}. Must be one of {valid_fields}"
            )

        # Prepare request
        form_data = {
            "name": name,
            "field": field,
            "rows": str(rows),
            "advanced": "true" if advanced else "false"
        }

        # Execute request
        data = self._make_request(self.lookup_url, form_data)

        # Response is a dict mapping entity names to counts
        # Example: {"MICROSOFT CORPORATION": 98262, "MICROSOFT CORP": 46, ...}
        entity_counts = data if isinstance(data, dict) else {}

        return LookupResult(
            entity_counts=entity_counts,
            total_unique_names=len(entity_counts),
            field=field
        )

    def search_company_by_name(self, name: str) -> CorporateTreeResult:
        """
        Search for companies by name in corporate tree.

        Args:
            name: Company name to search (partial match)

        Returns:
            CorporateTreeResult with matching companies

        Raises:
            MinesoftAPIError: If request fails
        """
        # Prepare request
        form_data = {"name": name}

        # Execute request
        data = self._make_request(self.corporatetree_name_url, form_data)

        # Response is a list of company objects
        companies = []
        if isinstance(data, list):
            for company_data in data:
                companies.append(CompanyInfo(**company_data))

        return CorporateTreeResult(
            companies=companies,
            total_found=len(companies)
        )

    def search_company_by_ticker(self, ticker: str) -> CorporateTreeResult:
        """
        Search for companies by stock ticker symbol.

        Args:
            ticker: Stock ticker symbol (e.g., "MSFT", "AAPL")

        Returns:
            CorporateTreeResult with matching companies

        Raises:
            MinesoftAPIError: If request fails
        """
        # Prepare request
        form_data = {"ticker": ticker}

        # Execute request
        data = self._make_request(self.corporatetree_ticker_url, form_data)

        # Response is a list of company objects
        companies = []
        if isinstance(data, list):
            for company_data in data:
                companies.append(CompanyInfo(**company_data))

        return CorporateTreeResult(
            companies=companies,
            total_found=len(companies)
        )

    def get_company_subsidiaries(self, ultimate_owner_id: int) -> CorporateTreeResult:
        """
        Get all subsidiaries for a given ultimate owner.

        Args:
            ultimate_owner_id: Ultimate owner ID from corporate tree

        Returns:
            CorporateTreeResult with all subsidiaries

        Raises:
            MinesoftAPIError: If request fails
        """
        # Prepare request
        form_data = {"id": str(ultimate_owner_id)}

        # Execute request
        data = self._make_request(self.corporatetree_subsidiaries_url, form_data)

        # Response is a list of company objects
        companies = []
        if isinstance(data, list):
            for company_data in data:
                companies.append(CompanyInfo(**company_data))

        return CorporateTreeResult(
            companies=companies,
            total_found=len(companies)
        )
