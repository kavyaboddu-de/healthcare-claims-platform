SELECT * FROM mart_provider ORDER BY denial_rate DESC;
SELECT * FROM mart_status;
SELECT * FROM mart_denials ORDER BY claims DESC;
SELECT SUM(billed) AS pending_billed FROM fact_claims WHERE status='Pending';
