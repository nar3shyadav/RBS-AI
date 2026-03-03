/**
 * R.B.S.AI Load Test — k6
 * Tests: 5 concurrent users, 60s duration, /rag/query endpoint
 * Target: p95 <= 5000ms, avg <= 5000ms
 *
 * Usage:
 *   k6 run scripts/load_test.js -e JWT_TOKEN=<valid_test_token>
 */
import http from "k6/http";
import { check, sleep } from "k6";
import { Trend, Rate } from "k6/metrics";

const queryLatency = new Trend("query_latency");
const successRate = new Rate("success_rate");

export const options = {
    vus: 5,
    duration: "60s",
    thresholds: {
        http_req_duration: ["p(95)<5000", "avg<5000"],
        success_rate: ["rate>0.95"],
    },
};

const BASE_URL = __ENV.BASE_URL || "http://localhost:4000";
const JWT_TOKEN = __ENV.JWT_TOKEN || "REPLACE_WITH_VALID_TEST_JWT";

const TEST_QUERIES = [
    "What is the standard commission rate for residential sales?",
    "How do I handle a contract of sale for off-plan properties?",
    "What documentation is required for a rental appraisal?",
    "Explain the cooling-off period for property purchases.",
    "What are the compliance requirements for property management?",
];

export default function () {
    const query = TEST_QUERIES[Math.floor(Math.random() * TEST_QUERIES.length)];

    const res = http.post(
        `${BASE_URL}/rag/query`,
        JSON.stringify({ query }),
        {
            headers: {
                "Content-Type": "application/json",
                Authorization: `Bearer ${JWT_TOKEN}`,
            },
            timeout: "10s",
        }
    );

    const ok =
        res.status === 200 &&
        check(res, {
            "status is 200": (r) => r.status === 200,
            "has answer": (r) => {
                try {
                    const body = JSON.parse(r.body as string);
                    return typeof body.answer === "string" && body.answer.length > 0;
                } catch {
                    return false;
                }
            },
        });

    queryLatency.add(res.timings.duration);
    successRate.add(ok);

    sleep(1);
}
