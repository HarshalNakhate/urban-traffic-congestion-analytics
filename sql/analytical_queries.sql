-- =============================================================================
-- Urban Traffic Congestion & Accident Hotspot Analytics
-- Core Analytical SQL Queries
-- =============================================================================

-- -----------------------------------------------------------------------------
-- q1_congestion_by_borough:
-- Average congestion score, off-peak baseline, peak-hour mean (7-9AM, 4-7PM),
-- and peak-hour delta grouped by borough.
-- -----------------------------------------------------------------------------
SELECT
    l.borough,
    ROUND(AVG(tv.congestion_score), 2) AS avg_congestion_score,
    ROUND(AVG(CASE
        WHEN tv.hour_of_day IN (7, 8, 9, 16, 17, 18, 19) THEN tv.congestion_score
    END), 2) AS peak_congestion_score,
    ROUND(AVG(CASE
        WHEN tv.hour_of_day NOT IN (7, 8, 9, 16, 17, 18, 19) THEN tv.congestion_score
    END), 2) AS offpeak_congestion_score,
    ROUND(
        AVG(CASE WHEN tv.hour_of_day IN (7, 8, 9, 16, 17, 18, 19) THEN tv.congestion_score END) -
        AVG(CASE WHEN tv.hour_of_day NOT IN (7, 8, 9, 16, 17, 18, 19) THEN tv.congestion_score END),
        2
    ) AS peak_hour_delta,
    ROUND(AVG(tv.avg_speed_mph), 2) AS avg_speed_mph,
    SUM(tv.vehicle_count) AS total_vehicle_volume
FROM traffic_volume tv
JOIN locations l ON tv.location_id = l.location_id
GROUP BY l.borough
ORDER BY avg_congestion_score DESC;


-- -----------------------------------------------------------------------------
-- q2_weekly_congestion_matrix:
-- 7x24 pivot matrix (day_of_week x hour_of_day) of mean congestion scores.
-- -----------------------------------------------------------------------------
SELECT
    tv.day_of_week,
    ROUND(AVG(CASE WHEN tv.hour_of_day = 0  THEN tv.congestion_score END), 1) AS h00,
    ROUND(AVG(CASE WHEN tv.hour_of_day = 1  THEN tv.congestion_score END), 1) AS h01,
    ROUND(AVG(CASE WHEN tv.hour_of_day = 2  THEN tv.congestion_score END), 1) AS h02,
    ROUND(AVG(CASE WHEN tv.hour_of_day = 3  THEN tv.congestion_score END), 1) AS h03,
    ROUND(AVG(CASE WHEN tv.hour_of_day = 4  THEN tv.congestion_score END), 1) AS h04,
    ROUND(AVG(CASE WHEN tv.hour_of_day = 5  THEN tv.congestion_score END), 1) AS h05,
    ROUND(AVG(CASE WHEN tv.hour_of_day = 6  THEN tv.congestion_score END), 1) AS h06,
    ROUND(AVG(CASE WHEN tv.hour_of_day = 7  THEN tv.congestion_score END), 1) AS h07,
    ROUND(AVG(CASE WHEN tv.hour_of_day = 8  THEN tv.congestion_score END), 1) AS h08,
    ROUND(AVG(CASE WHEN tv.hour_of_day = 9  THEN tv.congestion_score END), 1) AS h09,
    ROUND(AVG(CASE WHEN tv.hour_of_day = 10 THEN tv.congestion_score END), 1) AS h10,
    ROUND(AVG(CASE WHEN tv.hour_of_day = 11 THEN tv.congestion_score END), 1) AS h11,
    ROUND(AVG(CASE WHEN tv.hour_of_day = 12 THEN tv.congestion_score END), 1) AS h12,
    ROUND(AVG(CASE WHEN tv.hour_of_day = 13 THEN tv.congestion_score END), 1) AS h13,
    ROUND(AVG(CASE WHEN tv.hour_of_day = 14 THEN tv.congestion_score END), 1) AS h14,
    ROUND(AVG(CASE WHEN tv.hour_of_day = 15 THEN tv.congestion_score END), 1) AS h15,
    ROUND(AVG(CASE WHEN tv.hour_of_day = 16 THEN tv.congestion_score END), 1) AS h16,
    ROUND(AVG(CASE WHEN tv.hour_of_day = 17 THEN tv.congestion_score END), 1) AS h17,
    ROUND(AVG(CASE WHEN tv.hour_of_day = 18 THEN tv.congestion_score END), 1) AS h18,
    ROUND(AVG(CASE WHEN tv.hour_of_day = 19 THEN tv.congestion_score END), 1) AS h19,
    ROUND(AVG(CASE WHEN tv.hour_of_day = 20 THEN tv.congestion_score END), 1) AS h20,
    ROUND(AVG(CASE WHEN tv.hour_of_day = 21 THEN tv.congestion_score END), 1) AS h21,
    ROUND(AVG(CASE WHEN tv.hour_of_day = 22 THEN tv.congestion_score END), 1) AS h22,
    ROUND(AVG(CASE WHEN tv.hour_of_day = 23 THEN tv.congestion_score END), 1) AS h23
FROM traffic_volume tv
GROUP BY tv.day_of_week
ORDER BY CASE tv.day_of_week
    WHEN 'Mon' THEN 1 WHEN 'Tue' THEN 2 WHEN 'Wed' THEN 3
    WHEN 'Thu' THEN 4 WHEN 'Fri' THEN 5 WHEN 'Sat' THEN 6 WHEN 'Sun' THEN 7
END;


-- -----------------------------------------------------------------------------
-- q3_highest_risk_corridors:
-- Top 10 corridors ranked by Composite Intervention Risk Score (0-100),
-- total incident count, and recent vs prior trend direction (UP/DOWN).
-- Risk_Score = min(100, 0.40 * S_accident + 0.35 * C_congestion + 0.25 * V_trend)
-- -----------------------------------------------------------------------------
WITH max_dt AS (
    SELECT MAX(timestamp) AS latest_ts FROM accidents
),
corridor_congestion AS (
    SELECT
        location_id,
        AVG(congestion_score) AS mean_congestion
    FROM traffic_volume
    GROUP BY location_id
),
corridor_accidents AS (
    SELECT
        a.location_id,
        COUNT(*) AS total_incidents,
        SUM(a.severity_weight) AS total_severity_weight,
        SUM(CASE WHEN a.timestamp >= datetime(m.latest_ts, '-14 days') THEN a.severity_weight ELSE 0 END) AS recent_14d_weight,
        SUM(CASE WHEN a.timestamp >= datetime(m.latest_ts, '-28 days')
                  AND a.timestamp <  datetime(m.latest_ts, '-14 days') THEN a.severity_weight ELSE 0 END) AS prior_14d_weight,
        SUM(CASE WHEN a.timestamp >= datetime(m.latest_ts, '-7 days') THEN 1 ELSE 0 END) AS recent_7d_count,
        SUM(CASE WHEN a.timestamp >= datetime(m.latest_ts, '-14 days')
                  AND a.timestamp <  datetime(m.latest_ts, '-7 days') THEN 1 ELSE 0 END) AS prior_7d_count
    FROM accidents a
    CROSS JOIN max_dt m
    GROUP BY a.location_id
),
scored AS (
    SELECT
        l.location_id,
        l.corridor_name,
        l.borough,
        COALESCE(ca.total_incidents, 0) AS total_incidents,
        COALESCE(ca.total_severity_weight, 0) AS total_severity_weight,
        COALESCE(cc.mean_congestion, 0) AS c_congestion,
        (COALESCE(ca.total_severity_weight, 0) * 100.0) /
            NULLIF(MAX(COALESCE(ca.total_severity_weight, 0)) OVER (), 0) AS s_accident,
        -- Normalize 14-day rolling growth rate to 0-100 centered at 50
        MIN(100.0, MAX(0.0, 50.0 + 50.0 * (
            (COALESCE(ca.recent_14d_weight, 0) - COALESCE(ca.prior_14d_weight, 0)) * 1.0 /
            MAX(1.0, COALESCE(ca.prior_14d_weight, 1))
        ))) AS v_trend,
        CASE
            WHEN COALESCE(ca.recent_14d_weight, 0) >= COALESCE(ca.prior_14d_weight, 0) THEN 'UP'
            ELSE 'DOWN'
        END AS trend_direction
    FROM locations l
    LEFT JOIN corridor_congestion cc ON l.location_id = cc.location_id
    LEFT JOIN corridor_accidents ca ON l.location_id = ca.location_id
)
SELECT
    corridor_name,
    borough,
    ROUND(MIN(100.0, 0.40 * COALESCE(s_accident, 0) + 0.35 * c_congestion + 0.25 * v_trend), 1) AS risk_score,
    total_incidents,
    ROUND(s_accident, 1) AS s_accident,
    ROUND(c_congestion, 1) AS c_congestion,
    ROUND(v_trend, 1) AS v_trend,
    trend_direction
FROM scored
ORDER BY risk_score DESC
LIMIT 10;


-- -----------------------------------------------------------------------------
-- q4_targeted_intervention_windows:
-- Exact (corridor_name, day_of_week, hour_of_day) pairs exceeding Risk_Score >= 75
-- with recommended resource allocation from the Targeted Intervention Matrix.
-- -----------------------------------------------------------------------------
WITH max_dt AS (
    SELECT MAX(timestamp) AS latest_ts FROM accidents
),
window_congestion AS (
    SELECT
        location_id,
        day_of_week,
        hour_of_day,
        AVG(congestion_score) AS mean_congestion
    FROM traffic_volume
    GROUP BY location_id, day_of_week, hour_of_day
),
window_accidents AS (
    SELECT
        a.location_id,
        CASE CAST(strftime('%w', a.timestamp) AS INTEGER)
            WHEN 0 THEN 'Sun' WHEN 1 THEN 'Mon' WHEN 2 THEN 'Tue'
            WHEN 3 THEN 'Wed' WHEN 4 THEN 'Thu' WHEN 5 THEN 'Fri' WHEN 6 THEN 'Sat'
        END AS day_of_week,
        CAST(strftime('%H', a.timestamp) AS INTEGER) AS hour_of_day,
        SUM(a.severity_weight) AS window_weight,
        COUNT(*) AS window_incidents,
        SUM(CASE WHEN a.timestamp >= datetime(m.latest_ts, '-14 days') THEN a.severity_weight ELSE 0 END) AS recent_14d,
        SUM(CASE WHEN a.timestamp >= datetime(m.latest_ts, '-28 days')
                  AND a.timestamp <  datetime(m.latest_ts, '-14 days') THEN a.severity_weight ELSE 0 END) AS prior_14d
    FROM accidents a
    CROSS JOIN max_dt m
    GROUP BY a.location_id, day_of_week, hour_of_day
),
scored_windows AS (
    SELECT
        l.corridor_name,
        l.borough,
        wc.day_of_week,
        wc.hour_of_day,
        COALESCE(wa.window_incidents, 0) AS incident_count,
        wc.mean_congestion AS c_congestion,
        MIN(100.0, (COALESCE(wa.window_weight, 0) * 100.0) / 12.0) AS s_accident,
        MIN(100.0, MAX(0.0, 50.0 + 50.0 * (
            (COALESCE(wa.recent_14d, 0) - COALESCE(wa.prior_14d, 0)) * 1.0 /
            MAX(1.0, COALESCE(wa.prior_14d, 1))
        ))) AS v_trend
    FROM window_congestion wc
    JOIN locations l ON wc.location_id = l.location_id
    LEFT JOIN window_accidents wa
        ON wc.location_id = wa.location_id
       AND wc.day_of_week = wa.day_of_week
       AND wc.hour_of_day = wa.hour_of_day
)
SELECT
    corridor_name,
    borough,
    day_of_week,
    hour_of_day,
    incident_count,
    ROUND(MIN(100.0, 0.40 * COALESCE(s_accident, 0) + 0.35 * c_congestion + 0.25 * v_trend), 1) AS risk_score,
    CASE
        WHEN MIN(100.0, 0.40 * COALESCE(s_accident, 0) + 0.35 * c_congestion + 0.25 * v_trend) >= 80
            THEN 'Deploy Traffic Enforcement Officers + Dynamic Signal Timing Override'
        ELSE 'Deploy VMS Boards + Automated Speed/Red-Light Camera Audit'
    END AS recommended_intervention
FROM scored_windows
WHERE MIN(100.0, 0.40 * COALESCE(s_accident, 0) + 0.35 * c_congestion + 0.25 * v_trend) >= 75
ORDER BY risk_score DESC, hour_of_day ASC;


-- -----------------------------------------------------------------------------
-- q5_resource_deployment_impact:
-- Daily time-series of deployed Officers, Signal Units, and VMS Boards
-- correlated with daily incident counts and post-intervention risk delta.
-- -----------------------------------------------------------------------------
WITH daily_deployments AS (
    SELECT
        deployment_date,
        SUM(officers_assigned) AS total_officers,
        SUM(signal_units_active) AS total_signal_units,
        SUM(vms_boards_deployed) AS total_vms_boards,
        ROUND(AVG(post_intervention_risk_delta), 2) AS avg_risk_delta
    FROM resource_deployments
    GROUP BY deployment_date
),
daily_accidents AS (
    SELECT
        DATE(timestamp) AS accident_date,
        COUNT(*) AS daily_incidents,
        SUM(severity_weight) AS daily_severity_weight
    FROM accidents
    GROUP BY DATE(timestamp)
)
SELECT
    dd.deployment_date,
    dd.total_officers,
    dd.total_signal_units,
    dd.total_vms_boards,
    COALESCE(da.daily_incidents, 0) AS daily_incidents,
    COALESCE(da.daily_severity_weight, 0) AS daily_severity_weight,
    dd.avg_risk_delta
FROM daily_deployments dd
LEFT JOIN daily_accidents da ON dd.deployment_date = da.accident_date
ORDER BY dd.deployment_date ASC;
