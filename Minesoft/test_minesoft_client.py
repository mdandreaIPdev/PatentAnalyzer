"""
Unit tests for Minesoft API client
"""

import pytest
from unittest.mock import Mock, patch
from src.utils.minesoft_client import (
    MinesoftClient,
    MinesoftAPIError
)
from src.utils.rate_limiter import RateLimitError


@pytest.fixture
def mock_env(monkeypatch):
    """Mock environment variables"""
    monkeypatch.setenv("MINESOFT_API_KEY", "test_key_123")


@pytest.fixture
def mock_httpx_client():
    """Mock httpx client"""
    with patch('src.utils.minesoft_client.httpx.Client') as mock:
        yield mock


def test_client_initialization_with_api_key(mock_env):
    """Test client initializes with API key"""
    client = MinesoftClient()
    assert client.api_key == "test_key_123"
    assert "origin-api.minesoft.com" in client.query_url


def test_client_initialization_without_api_key(monkeypatch):
    """Test client raises error without API key"""
    # Remove the env var to ensure no fallback
    monkeypatch.delenv("MINESOFT_API_KEY", raising=False)
    with pytest.raises(MinesoftAPIError, match="MINESOFT_API_KEY"):
        MinesoftClient(api_key=None)


def test_strip_html():
    """Test HTML stripping functionality"""
    client = MinesoftClient(api_key="test")

    # Basic HTML tags
    assert client._strip_html("<p>Hello World</p>") == "Hello World"

    # HTML entities
    assert client._strip_html("&lt;foo&gt; &amp; &quot;bar&quot;") == '<foo> & "bar"'

    # Multiple spaces
    assert client._strip_html("Hello    World") == "Hello World"

    # None input
    assert client._strip_html(None) == ""


def test_format_date():
    """Test date formatting"""
    client = MinesoftClient(api_key="test")

    assert client._format_date(20231215) == "2023-12-15"
    assert client._format_date("20230101") == "2023-01-01"
    assert client._format_date(None) is None
    assert client._format_date("invalid") == "invalid"


def test_cache_operations():
    """Test cache set/get operations"""
    from src.utils.minesoft_client import Cache

    cache = Cache(ttl_minutes=1)

    # Set and get
    cache.set("key1", "value1")
    assert cache.get("key1") == "value1"

    # Non-existent key
    assert cache.get("key2") is None

    # Clear cache
    cache.clear()
    assert cache.get("key1") is None


def test_search_patents_mock_response(mock_env):
    """Test patent search with mocked API response"""
    client = MinesoftClient()

    # Mock the _make_request method
    mock_response = {
        "numFound": 2,
        "docs": [
            {"id": "US1234567", "score": 10.5},
            {"id": "US7654321", "score": 8.3}
        ]
    }

    with patch.object(client, '_make_request', return_value=mock_response):
        with patch.object(client, '_bulk_get_publications', return_value={}):
            result = client.search_patents("lithium battery", max_results=10, get_full_text=False)

            assert result.total_results == 2
            assert len(result.patents) == 2
            assert result.patents[0].id == "US1234567"
            assert result.patents[0].score == 10.5
            assert result.search_query == "lithium battery"


def test_get_patent_details_mock(mock_env):
    """Test getting patent details with mocked response"""
    client = MinesoftClient()

    mock_response = {
        "publicationnumber": "US1234567B2",
        "titles": ["Improved Lithium Battery Separator"],
        "abstracts": ["A novel ceramic-coated separator for lithium batteries."],
        "claims": ["1. A separator comprising..."],
        "publicationdate": 20231215,
        "assignees": [{"name": "Test Corp"}],
        "inventors": [{"name": "John Doe"}]
    }

    with patch.object(client, '_make_request', return_value=mock_response):
        patent = client.get_patent_details("US1234567")

        assert patent is not None
        assert patent.id == "US1234567"
        assert patent.title == "Improved Lithium Battery Separator"
        assert patent.assignee == "Test Corp"
        assert patent.publication_date == "2023-12-15"


def test_api_error_handling(mock_env):
    """Test API error handling"""
    client = MinesoftClient()

    # Mock 429 rate limit error and time.sleep to avoid delays
    with patch.object(client.client, 'post') as mock_post, \
         patch('time.sleep'):
        mock_response = Mock()
        mock_response.status_code = 429
        mock_response.text = "Rate limit exceeded"
        mock_post.return_value = mock_response

        with pytest.raises(RateLimitError, match="Rate limit"):
            client._make_request("http://test.com", {})


def test_parse_publication_response(mock_env):
    """Test parsing of publication API response"""
    client = MinesoftClient()

    data = {
        "publicationnumber": "US1234567",
        "titles": ["<b>Test Title</b>"],
        "abstracts": ["<p>Test abstract</p>"],
        "claims": ["<claim>1. A device...</claim>"],
        "description": "Detailed description",
        "publicationdate": 20231001,
        "applicationdate": 20220501,
        "assignees": [{"name": "Acme Corp"}],
        "inventors": [{"name": "Jane Smith"}],
        "claimscount": 20,
        "independentclaimscount": 3
    }

    patent = client._parse_publication_response("US1234567", data)

    assert patent.title == "Test Title"
    assert patent.abstract == "Test abstract"
    assert patent.assignee == "Acme Corp"
    assert patent.claims_count == 20
    assert patent.independent_claims_count == 3
    assert "1. A device..." in patent.claims[0]


def test_bulk_get_publications():
    """Test bulk publications endpoint"""
    client = MinesoftClient(api_key="test")

    with patch.object(client, '_make_request') as mock_request:
        mock_request.return_value = {
            "publications": [
                {
                    "id": "US-1-A",
                    "titles": ["Patent 1"],
                    "abstracts": ["Abstract 1"],
                    "publicationnumber": "US1"
                },
                {
                    "id": "US-2-B",
                    "titles": ["Patent 2"],
                    "abstracts": ["Abstract 2"],
                    "publicationnumber": "US2"
                }
            ]
        }

        patents = client.bulk_get_publications(["US-1-A", "US-2-B"])

        assert len(patents) == 2
        assert patents[0].title == "Patent 1"
        assert patents[1].title == "Patent 2"
        mock_request.assert_called_once()


def test_get_stats():
    """Test stats endpoint"""
    client = MinesoftClient(api_key="test")

    with patch.object(client, '_make_request') as mock_request:
        mock_request.return_value = {
            "count": 1000,
            "country": {
                "buckets": [
                    {"val": "US", "count": 500},
                    {"val": "EP", "count": 300}
                ]
            }
        }

        stats = client.get_stats(
            query="pa=tesla",
            dimension1="country",
            limit1=10
        )

        assert stats.count == 1000
        assert stats.dimension1_name == "country"
        assert len(stats.dimension1_buckets) == 2
        assert stats.dimension1_buckets[0].val == "US"
        assert stats.dimension1_buckets[0].count == 500


def test_get_stats_with_integer_years():
    """Test stats endpoint with integer year values (regression test for Pydantic validation bug)"""
    client = MinesoftClient(api_key="test")

    with patch.object(client, '_make_request') as mock_request:
        # Simulate API returning integer years (as it does in production)
        mock_request.return_value = {
            "count": 216,
            "publicationyear": {
                "buckets": [
                    {"val": 2025, "count": 150},  # Integer, not string!
                    {"val": 2024, "count": 50},
                    {"val": 2023, "count": 16}
                ]
            }
        }

        stats = client.get_stats(
            query="PA=(Test Company)",
            dimension1="publicationyear",
            limit1=10
        )

        assert stats.count == 216
        assert stats.dimension1_name == "publicationyear"
        assert len(stats.dimension1_buckets) == 3
        # Verify integer values are preserved (not coerced to strings)
        assert stats.dimension1_buckets[0].val == 2025
        assert isinstance(stats.dimension1_buckets[0].val, int)
        assert stats.dimension1_buckets[0].count == 150


def test_get_last_modified():
    """Test lastmodified endpoint"""
    client = MinesoftClient(api_key="test")

    with patch.object(client, '_make_request') as mock_request:
        mock_request.return_value = {
            "LastCreatedLoadID": "20231001_123",
            "LastModifiedLoadID": "20231002_456"
        }

        result = client.get_last_modified()

        assert result.last_created_load_id == "20231001_123"
        assert result.last_modified_load_id == "20231002_456"


def test_query_update():
    """Test queryupdate endpoint"""
    client = MinesoftClient(api_key="test")

    with patch.object(client, '_make_request') as mock_request:
        mock_request.return_value = {
            "numFound": 150,
            "cursor": "abc123",
            "maxScore": 9.5,
            "numFoundExact": True,
            "docs": [
                {"id": "US-1-A"},
                {"id": "US-2-B"}
            ]
        }

        result = client.query_update(
            query="pa=moderna",
            from_date_indexed="2023-01-01",
            rows=100
        )

        assert result.num_found == 150
        assert result.cursor == "abc123"
        assert result.max_score == 9.5
        assert len(result.docs) == 2


def test_get_links():
    """Test getlinks endpoint"""
    client = MinesoftClient(api_key="test")

    with patch.object(client, '_make_request') as mock_request:
        mock_request.return_value = {
            "id": "US-6938076-B2",
            "PdfURL": "http://example.com/US6938076B2.pdf",
            "FamilytreeURL": "http://example.com/familytree/123"
        }

        links = client.get_links("US-6938076-B2")

        assert links.id == "US-6938076-B2"
        assert links.pdf_url == "http://example.com/US6938076B2.pdf"
        assert links.family_tree_url == "http://example.com/familytree/123"


def test_bulk_get_publications_max_limit():
    """Test bulk publications enforces max 100 limit"""
    client = MinesoftClient(api_key="test")

    patent_ids = [f"US-{i}-A" for i in range(101)]

    with pytest.raises(MinesoftAPIError, match="Maximum 100"):
        client.bulk_get_publications(patent_ids)


# ============================================================================
# API GUARDRAILS TESTS (Turn 102)
# ============================================================================

def test_guardrail_thresholds_are_set():
    """Test that guardrail threshold constants are properly defined"""
    assert MinesoftClient.WARN_THRESHOLD == 1000
    assert MinesoftClient.STATS_THRESHOLD == 5000
    assert MinesoftClient.BIBLIO_THRESHOLD == 10000
    assert MinesoftClient.HARD_LIMIT == 25000


def test_get_result_count_basic():
    """Test _get_result_count returns correct count"""
    client = MinesoftClient(api_key="test")

    with patch.object(client, '_make_request') as mock_request:
        mock_request.return_value = {"numFound": 1234}

        count = client._get_result_count("TA=(test)")

        assert count == 1234
        mock_request.assert_called_once()
        # Verify it requests 0 rows (count only)
        call_args = mock_request.call_args[0][1]
        assert call_args["rows"] == "0"


def test_estimate_time_no_full_text():
    """Test time estimation for biblio-only queries"""
    client = MinesoftClient(api_key="test")

    # Biblio-only should be very fast
    time_estimate = client._estimate_time(10000, get_full_text=False)
    assert time_estimate == 2  # Should be 2 seconds


def test_estimate_time_with_full_text():
    """Test time estimation for full text queries"""
    client = MinesoftClient(api_key="test")

    # 100 patents = 1 batch
    time_estimate = client._estimate_time(100, get_full_text=True)
    assert time_estimate == 1  # 1 batch * 0.6 = 0.6, rounded to 1

    # 1000 patents = 10 batches
    time_estimate = client._estimate_time(1000, get_full_text=True)
    assert time_estimate == 6  # 10 batches * 0.6 = 6 seconds

    # 10000 patents = 100 batches
    time_estimate = client._estimate_time(10000, get_full_text=True)
    assert time_estimate == 60  # 100 batches * 0.6 = 60 seconds


def test_guardrail_warn_threshold_triggered(mock_env, caplog):
    """Test warning is logged when result count exceeds WARN_THRESHOLD"""
    client = MinesoftClient()

    with patch.object(client, '_get_result_count', return_value=2000), \
         patch.object(client, '_search_patents_paginated') as mock_paginated:

        mock_paginated.return_value = Mock(total_results=2000, patents=[], search_query="test", search_time=1.0)

        client.search_patents("TA=(test)", fetch_all=True)

        # Should trigger warning (>1000)
        assert "⏱️ Large result set: 2,000 patents" in caplog.text


def test_guardrail_stats_threshold_triggered(mock_env, caplog):
    """Test stats suggestion when result count exceeds STATS_THRESHOLD"""
    client = MinesoftClient()

    with patch.object(client, '_get_result_count', return_value=6000), \
         patch.object(client, '_search_patents_paginated') as mock_paginated:

        mock_paginated.return_value = Mock(total_results=6000, patents=[], search_query="test", search_time=1.0)

        # Should auto-switch to biblio mode and suggest stats
        client.search_patents("TA=(test)", fetch_all=True, get_full_text=True)

        # Check that stats suggestion appears
        assert "💡 RECOMMENDATION: Use get_stats()" in caplog.text
        assert "Switching to biblio-only mode" in caplog.text

        # Verify it called with get_full_text=False (auto-switched)
        mock_paginated.assert_called_once()
        assert mock_paginated.call_args[1]['get_full_text'] is False


def test_guardrail_biblio_threshold_triggered(mock_env, caplog):
    """Test force biblio mode when result count exceeds BIBLIO_THRESHOLD"""
    client = MinesoftClient()

    with patch.object(client, '_get_result_count', return_value=12000), \
         patch.object(client, '_search_patents_paginated') as mock_paginated:

        mock_paginated.return_value = Mock(total_results=12000, patents=[], search_query="test", search_time=1.0)

        client.search_patents("TA=(test)", fetch_all=True, get_full_text=True)

        # Should force biblio-only mode
        assert "🛑 Result set too large (12,000 patents)" in caplog.text
        assert "Auto-switching to biblio-only mode" in caplog.text

        # Verify it called with get_full_text=False
        mock_paginated.assert_called_once()
        assert mock_paginated.call_args[1]['get_full_text'] is False


def test_guardrail_hard_limit_triggered(mock_env):
    """Test error is raised when result count exceeds HARD_LIMIT"""
    client = MinesoftClient()

    with patch.object(client, '_get_result_count', return_value=30000):

        with pytest.raises(MinesoftAPIError) as exc_info:
            client.search_patents("TA=(test)", fetch_all=True, get_full_text=True)

        # Check error message contains guidance
        error_msg = str(exc_info.value)
        assert "🚫 Cannot fetch full text for 30,000 patents" in error_msg
        assert "hard limit: 25,000" in error_msg
        assert "get_stats()" in error_msg
        assert "Alternative options:" in error_msg


def test_guardrail_force_full_text_bypasses_limits(mock_env):
    """Test force_full_text=True bypasses guardrails"""
    client = MinesoftClient()

    with patch.object(client, '_get_result_count', return_value=30000), \
         patch.object(client, '_search_patents_paginated') as mock_paginated:

        mock_paginated.return_value = Mock(total_results=30000, patents=[], search_query="test", search_time=1.0)

        # Should NOT raise error with force_full_text=True
        client.search_patents("TA=(test)", fetch_all=True, get_full_text=True, force_full_text=True)

        # Should still fetch with full text
        mock_paginated.assert_called_once()
        assert mock_paginated.call_args[1]['get_full_text'] is True


def test_guardrail_suggest_stats_can_be_disabled(mock_env, caplog):
    """Test suggest_stats=False disables stats suggestions"""
    client = MinesoftClient()

    with patch.object(client, '_get_result_count', return_value=6000), \
         patch.object(client, '_search_patents_paginated') as mock_paginated:

        mock_paginated.return_value = Mock(total_results=6000, patents=[], search_query="test", search_time=1.0)

        client.search_patents("TA=(test)", fetch_all=True, get_full_text=True, suggest_stats=False)

        # Should NOT show stats suggestion
        assert "💡 RECOMMENDATION: Use get_stats()" not in caplog.text


def test_progress_callback_in_bulk_fetch():
    """Test progress callback is called during bulk fetch"""
    client = MinesoftClient(api_key="test")

    # Create mock callback
    callback_calls = []

    def mock_callback(current, total, status):
        callback_calls.append((current, total, status))

    # Mock bulk_get_publications to avoid actual API calls
    with patch.object(client, 'bulk_get_publications', return_value=[]):
        client._bulk_get_publications(
            [f"US-{i}-A" for i in range(250)],  # 3 batches of 100
            progress_callback=mock_callback
        )

    # Should have called callback 3 times (one per batch)
    assert len(callback_calls) == 3
    assert callback_calls[0] == (1, 3, "Fetching batch 1/3 (100 patents)")
    assert callback_calls[1] == (2, 3, "Fetching batch 2/3 (100 patents)")
    assert callback_calls[2] == (3, 3, "Fetching batch 3/3 (50 patents)")


def test_progress_callback_none_handling():
    """Test that None progress_callback is handled gracefully"""
    client = MinesoftClient(api_key="test")

    # Should not raise error with None callback
    with patch.object(client, 'bulk_get_publications', return_value=[]):
        client._bulk_get_publications(
            [f"US-{i}-A" for i in range(100)],
            progress_callback=None  # Explicitly None
        )

    # Should succeed without errors


def test_guardrails_only_apply_to_fetch_all():
    """Test guardrails only trigger when fetch_all=True"""
    client = MinesoftClient(api_key="test")

    # Mock search response
    with patch.object(client, '_make_request') as mock_request, \
         patch.object(client, '_get_result_count') as mock_count:

        mock_request.return_value = {
            "docs": [{"id": "US-123-A", "score": 1.0}],
            "numFound": 50000  # Large count but fetch_all=False
        }

        # fetch_all=False should NOT trigger guardrails
        client.search_patents("TA=(test)", max_results=10, fetch_all=False)

        # _get_result_count should NOT be called for non-fetch_all queries
        mock_count.assert_not_called()


def test_progress_callback_passed_through_pagination():
    """Test progress callback is passed through to _bulk_get_publications"""
    client = MinesoftClient(api_key="test")

    callback_calls = []

    def mock_callback(current, total, status):
        callback_calls.append((current, total, status))

    with patch.object(client, '_make_request') as mock_request, \
         patch.object(client, '_bulk_get_publications', wraps=client._bulk_get_publications) as mock_bulk, \
         patch.object(client, 'bulk_get_publications', return_value=[]):

        mock_request.return_value = {
            "docs": [{"id": f"US-{i}-A", "score": 1.0} for i in range(100)],
            "numFound": 100
        }

        client._search_patents_paginated(
            "TA=(test)",
            get_full_text=True,
            progress_callback=mock_callback
        )

        # Verify callback was passed to _bulk_get_publications
        mock_bulk.assert_called_once()
        assert mock_bulk.call_args[1]['progress_callback'] == mock_callback


def test_lookup_assignee_names(mock_env):
    """Test entity name lookup for assignees"""
    client = MinesoftClient()

    mock_response = {
        "MICROSOFT CORPORATION": 98262,
        "MICROSOFT CORP": 46,
        "MICROSOFT": 66
    }

    with patch.object(client, '_make_request', return_value=mock_response):
        result = client.lookup(name="Microsoft", field="assignee", rows=20)

    assert result.total_unique_names == 3
    assert result.field == "assignee"
    assert result.entity_counts["MICROSOFT CORPORATION"] == 98262
    assert result.entity_counts["MICROSOFT CORP"] == 46


def test_lookup_inventor_names(mock_env):
    """Test entity name lookup for inventors"""
    client = MinesoftClient()

    mock_response = {
        "SMITH JOHN": 500,
        "SMITH JOHN A": 300,
        "SMITH J": 100
    }

    with patch.object(client, '_make_request', return_value=mock_response):
        result = client.lookup(name="John Smith", field="inventor")

    assert result.total_unique_names == 3
    assert result.field == "inventor"


def test_lookup_invalid_field(mock_env):
    """Test lookup with invalid field type"""
    client = MinesoftClient()

    with pytest.raises(MinesoftAPIError, match="Invalid field type"):
        client.lookup(name="Test", field="invalid_field")


def test_search_company_by_name(mock_env):
    """Test company search by name"""
    client = MinesoftClient()

    mock_response = [
        {
            "name": "Microsoft Corp",
            "id": 1808,
            "ultimate_owner_id": 1808,
            "parent_id": 1808,
            "country": "US",
            "status": "V",
            "category_name": "PUBLIC",
            "type": "O",
            "is_ultimate_owner": True,
            "child_count": 155,
            "ultimate_owner_number": 32791
        },
        {
            "name": "Microsoft Technology Licensing LLC",
            "id": 80897,
            "ultimate_owner_id": 1808,
            "parent_id": 1808,
            "country": "US",
            "status": "V",
            "category_name": "PRIVATE",
            "type": "S",
            "is_ultimate_owner": False,
            "child_count": 0,
            "ultimate_owner_number": 32791
        }
    ]

    with patch.object(client, '_make_request', return_value=mock_response):
        result = client.search_company_by_name("Microsoft")

    assert result.total_found == 2
    assert len(result.companies) == 2
    assert result.companies[0].name == "Microsoft Corp"
    assert result.companies[0].is_ultimate_owner is True
    assert result.companies[1].is_ultimate_owner is False


def test_search_company_by_ticker(mock_env):
    """Test company search by stock ticker"""
    client = MinesoftClient()

    mock_response = [
        {
            "name": "Apple Inc",
            "id": 12345,
            "ultimate_owner_id": 12345,
            "parent_id": 12345,
            "country": "US",
            "is_ultimate_owner": True,
            "child_count": 200,
            "provider_names": ["XNAS:AAPL"]
        }
    ]

    with patch.object(client, '_make_request', return_value=mock_response):
        result = client.search_company_by_ticker("AAPL")

    assert result.total_found == 1
    assert result.companies[0].name == "Apple Inc"
    assert result.companies[0].provider_names == ["XNAS:AAPL"]


def test_get_company_subsidiaries(mock_env):
    """Test getting company subsidiaries"""
    client = MinesoftClient()

    mock_response = [
        {
            "name": "Tesla Inc",
            "id": 1000,
            "ultimate_owner_id": 1000,
            "parent_id": 1000,
            "country": "US",
            "is_ultimate_owner": True,
            "child_count": 10
        },
        {
            "name": "Tesla Energy",
            "id": 1001,
            "ultimate_owner_id": 1000,
            "parent_id": 1000,
            "country": "US",
            "is_ultimate_owner": False,
            "child_count": 0
        },
        {
            "name": "Tesla Motors",
            "id": 1002,
            "ultimate_owner_id": 1000,
            "parent_id": 1000,
            "country": "US",
            "is_ultimate_owner": False,
            "child_count": 0
        }
    ]

    with patch.object(client, '_make_request', return_value=mock_response):
        result = client.get_company_subsidiaries(1000)

    assert result.total_found == 3
    assert len(result.companies) == 3
    # Verify ultimate owner is first
    ultimate = [c for c in result.companies if c.is_ultimate_owner]
    assert len(ultimate) == 1
    assert ultimate[0].name == "Tesla Inc"
    # Verify subsidiaries
    subsidiaries = [c for c in result.companies if not c.is_ultimate_owner]
    assert len(subsidiaries) == 2
