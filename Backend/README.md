# TidalHack AWS Lambda APIs

This repo is reorganized into three FastAPI services packaged as Lambda container images and deployed with AWS SAM.

## Services

- `services/anomaly-matching-api` — ILI anomaly matching + risk prediction
- `services/file-converter-api` — File conversion + growth prediction
- `services/matching-growth-api` — Matching + growth analysis wrapper (not deployed in single API)

## Prerequisites

- AWS SAM CLI installed
- Docker Desktop running
- AWS credentials configured for deploy

## Local Run (SAM)

```bash
sam build -t infra/sam/template.yaml
sam local start-api -t .aws-sam/build/template.yaml
```

## Deploy (SAM)

```bash
sam deploy --guided -t .aws-sam/build/template.yaml
```

## Stop & Undeploy

Stop local SAM:
```bash
# Press Ctrl+C in the terminal running `sam local start-api`
```

Delete the deployed stack:
```bash
sam delete --stack-name <stack-name> --region <region>
```

Notes:
- Find the stack name in `infra/sam/samconfig.toml` (or in the `sam deploy --guided` output).
- To skip prompts: `sam delete --stack-name <stack-name> --region <region> --no-prompts`
- If SAM created managed ECR repos, they are deleted with the stack. If you created custom ECR repos, delete them manually.

## Local Run (Direct Uvicorn)

Use this if you want to run a single service without SAM.

```bash
cd services/anomaly-matching-api
python -m pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

```bash
cd services/file-converter-api
python -m pip install -r requirements.txt
uvicorn app.main:app --reload --port 8001
```

```bash
cd services/matching-growth-api
python -m pip install -r requirements.txt
uvicorn app.main:app --reload --port 8002
```

## Example Calls

Set the API base URL from stack outputs:

```bash
export TIDAL_BACKEND_URL="https://.../prod"
```

Anomaly Matching routes:

```bash
curl "$TIDAL_BACKEND_URL/health"
curl -X POST "$TIDAL_BACKEND_URL/match?run1_year=2007&run2_year=2015&run1_date=2007-06-19&run2_date=2015-05-06" \
  -F "run1_file=@services/anomaly-matching-api/fixtures/testingdata/test2007.csv" \
  -F "run2_file=@services/anomaly-matching-api/fixtures/testingdata/test2015.csv"
curl -X POST "$TIDAL_BACKEND_URL/predict" \
  -F "run2_file=@services/anomaly-matching-api/fixtures/testingdata/test2015.csv"
```

File Converter routes:

```bash
curl -X POST "$TIDAL_BACKEND_URL/convert" -F "file=@services/file-converter-api/fixtures/test2007.csv"
curl -X POST "$TIDAL_BACKEND_URL/predict/growth" \
  -H "Content-Type: application/json" \
  -d '{"start_ft":0,"end_ft":1000}'
```

## Notes

- API Gateway HTTP APIs have request size limits (typically 10 MB). If your CSVs exceed that, use S3 presigned uploads and load from S3 inside the service.
- Frontend (ReactJS) can point to the deployed URLs. Replace your API base URLs with the outputs from `sam deploy` (or local `http://127.0.0.1:3000` when running SAM locally).
