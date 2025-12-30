-- Themis Database Aggregation Views
-- Creates materialized views for common query patterns

-- Bucket summary statistics
-- Shows overview of all buckets with qualification rates
DROP VIEW IF EXISTS v_bucket_summary;
CREATE VIEW v_bucket_summary AS
SELECT
    bucket_name,
    COUNT(*) as patent_count,
    ROUND(AVG(score), 3) as avg_score,
    ROUND(MAX(score), 3) as max_score,
    ROUND(MIN(score), 3) as min_score,
    ROUND(AVG(confidence), 3) as avg_confidence,
    COUNT(CASE WHEN decision = 'yes' THEN 1 END) as qualified_count,
    ROUND(100.0 * COUNT(CASE WHEN decision = 'yes' THEN 1 END) / COUNT(*), 1) as qualified_pct
FROM bucket_scores
GROUP BY bucket_name
ORDER BY qualified_count DESC;

-- Assignee × bucket strength matrix
-- Shows each company's performance across all buckets
DROP VIEW IF EXISTS v_assignee_bucket_matrix;
CREATE VIEW v_assignee_bucket_matrix AS
SELECT
    assignee,
    bucket_name,
    COUNT(*) as patent_count,
    ROUND(AVG(score), 3) as avg_score,
    ROUND(MAX(score), 3) as max_score,
    COUNT(CASE WHEN decision = 'yes' THEN 1 END) as qualified_count
FROM bucket_scores
WHERE assignee IS NOT NULL AND assignee != ''
GROUP BY assignee, bucket_name
HAVING patent_count > 0
ORDER BY assignee, avg_score DESC;

-- Top assignees per bucket (ranked)
-- Shows competitive landscape for each bucket
DROP VIEW IF EXISTS v_bucket_leaders_by_assignee;
CREATE VIEW v_bucket_leaders_by_assignee AS
SELECT
    bucket_name,
    assignee,
    patent_count,
    avg_score,
    qualified_count,
    ROW_NUMBER() OVER (PARTITION BY bucket_name ORDER BY qualified_count DESC, avg_score DESC) as rank
FROM v_assignee_bucket_matrix;

-- High-value patents (qualified in multiple buckets)
-- Identifies patents with broad applicability
DROP VIEW IF EXISTS v_multi_bucket_patents;
CREATE VIEW v_multi_bucket_patents AS
SELECT
    pub_number,
    assignee,
    title,
    COUNT(CASE WHEN decision = 'yes' THEN 1 END) as qualified_bucket_count,
    ROUND(AVG(score), 3) as avg_score,
    GROUP_CONCAT(CASE WHEN decision = 'yes' THEN bucket_name END, ', ') as qualified_buckets
FROM bucket_scores
GROUP BY pub_number, assignee, title
HAVING qualified_bucket_count >= 2
ORDER BY qualified_bucket_count DESC, avg_score DESC;

-- Bucket correlation analysis
-- Shows which buckets tend to score high together
DROP VIEW IF EXISTS v_bucket_correlations;
CREATE VIEW v_bucket_correlations AS
WITH bucket_pairs AS (
    SELECT
        b1.pub_number,
        b1.bucket_name as bucket1,
        b2.bucket_name as bucket2,
        b1.score as score1,
        b2.score as score2
    FROM bucket_scores b1
    JOIN bucket_scores b2 ON b1.pub_number = b2.pub_number AND b1.bucket_name < b2.bucket_name
)
SELECT
    bucket1,
    bucket2,
    COUNT(*) as patent_count,
    ROUND(AVG(score1), 3) as avg_score_bucket1,
    ROUND(AVG(score2), 3) as avg_score_bucket2,
    COUNT(CASE WHEN score1 > 0.7 AND score2 > 0.7 THEN 1 END) as both_high_count
FROM bucket_pairs
GROUP BY bucket1, bucket2
HAVING both_high_count >= 5
ORDER BY both_high_count DESC;

-- Verify views created successfully
SELECT
    'Views created successfully' as status,
    (SELECT COUNT(*) FROM v_bucket_summary) as buckets_in_summary,
    (SELECT COUNT(DISTINCT assignee) FROM v_assignee_bucket_matrix) as assignees_in_matrix,
    (SELECT COUNT(*) FROM v_multi_bucket_patents) as multi_bucket_patents;
