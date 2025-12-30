-- Themis Database Optimization Script
-- Creates indexes and normalized bucket_scores table for fast queries

-- Add indexes for performance on base patents table
CREATE INDEX IF NOT EXISTS idx_patents_pub_number ON patents(pub_number);
CREATE INDEX IF NOT EXISTS idx_patents_assignee ON patents(standardized_current_assignee);
CREATE INDEX IF NOT EXISTS idx_patents_app_year ON patents(app_year);
CREATE INDEX IF NOT EXISTS idx_patents_analyzed ON patents(bucketing_error) WHERE bucketing_error = 0;

-- Create normalized bucket_scores table by extracting from JSON
-- This denormalizes the bucket analysis for fast querying
DROP TABLE IF EXISTS bucket_scores;

CREATE TABLE bucket_scores AS
SELECT
    p.id as patent_id,
    p.pub_number,
    p.standardized_current_assignee as assignee,
    p.title,
    json_extract(value, '$.bucket_name') as bucket_name,
    CAST(json_extract(value, '$.relevance_score') AS REAL) as score,
    json_extract(value, '$.rationale') as rationale,
    json_extract(value, '$.decision') as decision,
    CAST(json_extract(value, '$.confidence') AS REAL) as confidence
FROM patents p,
     json_each(json_extract(p.buckets_json, '$.buckets.bucketing_results'))
WHERE p.buckets_json IS NOT NULL AND p.bucketing_error = 0;

-- Index the normalized bucket_scores table for all query patterns
CREATE INDEX IF NOT EXISTS idx_bucket_scores_bucket ON bucket_scores(bucket_name);
CREATE INDEX IF NOT EXISTS idx_bucket_scores_score ON bucket_scores(score DESC);
CREATE INDEX IF NOT EXISTS idx_bucket_scores_pub_number ON bucket_scores(pub_number);
CREATE INDEX IF NOT EXISTS idx_bucket_scores_assignee ON bucket_scores(assignee);
CREATE INDEX IF NOT EXISTS idx_bucket_scores_decision ON bucket_scores(decision);
CREATE INDEX IF NOT EXISTS idx_bucket_scores_bucket_score ON bucket_scores(bucket_name, score DESC);

-- Verify results
SELECT
    'Optimization complete' as status,
    COUNT(*) as total_bucket_scores,
    COUNT(DISTINCT pub_number) as unique_patents,
    COUNT(DISTINCT bucket_name) as unique_buckets
FROM bucket_scores;
