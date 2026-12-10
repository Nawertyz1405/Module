# Isolated scale experiment (500 / 1,000 requests per minute)

This branch does not change the public module URL or the existing Render deployment.

## What is integrated

* Optional private Cloudflare R2 result store, shared across instances.
* A separate Dockerfile and an opt-in Cloud Run deployment script.
* Up to 30 instances, 2 concurrent requests per instance, 2 vCPU / 2 GiB per instance, scale-to-zero, 55-second request deadline.
* Local budget 1,000/min **per process**, not a global gateway limit. AI provider limits remain separate.
* Keep the synchronous response contract for image operations. Cloud Run can buffer requests while scaling, but this is not a durable queue and requests may still time out or be rejected. No 202/job polling contract has been enabled.
* Existing result URLs retain the /images/{name} format; all instances can read the same R2 result. Expired results are inaccessible after 900 seconds. Physical deletion requires a private bucket lifecycle rule (for example, delete generated/ after one day).

## Before deploying

1. Use a dedicated test GCP project with billing deliberately enabled by its owner. Create an Artifact Registry repository, a dedicated service account with minimum permissions, and enable Cloud Run.
2. Create a private test R2 bucket; disable public bucket access. Create a bucket-scoped access key, configure lifecycle expiry, and set its S3 endpoint.
3. Put the R2 access ID, R2 secret and a distinct test app access token in Secret Manager as scale-r2-access-id, scale-r2-secret and scale-app-token. Grant the test service account access only to these secrets. Do not commit credentials.
4. Build and push Dockerfile.scale-test to the test registry. Set PROJECT_ID, IMAGE, SERVICE_ACCOUNT, R2_BUCKET, R2_ENDPOINT and CONFIRM_SCALE_TEST=YES. Run bash infra/scale-test/cloudrun.sh only after reviewing potential costs.
5. The service is IAM-private; authorize test callers using an identity token, never a public service-account key. Set PUBLIC_BASE_URL to the trusted test service URL if needed. For a direct client integration a separately authenticated gateway and end-to-end authorization design are still required.

## Acceptance

Run tests with synthetic or consented photos only. Use a controlled fixture host, never load-test third-party services; configure INPUT_IMAGE_HOSTS only for the authorized test host and preserve SSRF defenses. Test 500 and 1,000 requests/min for at least one minute each, then 100 simultaneous requests, cold starts, and a sustained run with cost monitoring. Track success/429/5xx, p50/p95/p99 latency, CPU/memory, instance count and result retrieval across instances. Do not report the rate as achieved until actual image processing and retrieval complete before the deadline. No load test has been performed against this cloud setup yet.
