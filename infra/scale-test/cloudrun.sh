#!/usr/bin/env bash
# Explicit opt-in deployment; never run against production. Requires configured
# billing, Artifact Registry, private R2 bucket and existing Secret Manager secrets.
set -euo pipefail
: "${PROJECT_ID:?test GCP project required}"
: "${IMAGE:?prebuilt scale-test image URI required}"
: "${R2_BUCKET:?private test bucket required}"
: "${R2_ENDPOINT:?R2 S3 endpoint required}"
: "${SERVICE_ACCOUNT:?dedicated test service account required}"
: "${CONFIRM_SCALE_TEST:?set to YES to authorize possible billing}"
[[ "$CONFIRM_SCALE_TEST" == YES ]] || exit 2
gcloud run deploy nawstore-scale-test \
  --project "$PROJECT_ID" --region asia-southeast1 \
  --image "$IMAGE" --service-account "$SERVICE_ACCOUNT" \
  --no-allow-unauthenticated --min-instances 0 --max-instances 30 \
  --cpu 2 --memory 2Gi --concurrency 2 --timeout 55 \
  --set-env-vars "IMAGE_STORE=r2,R2_BUCKET=$R2_BUCKET,R2_ENDPOINT=$R2_ENDPOINT,LOCAL_RATE_LIMIT_PER_MINUTE=1000,MAX_CONCURRENT=2,COMPOSE_QUEUE_SECONDS=15,IMAGE_TTL_SECONDS=900" \
  --set-secrets "AWS_ACCESS_KEY_ID=scale-r2-access-id:latest,AWS_SECRET_ACCESS_KEY=scale-r2-secret:latest,APP_ACCESS_TOKEN=scale-app-token:latest"
