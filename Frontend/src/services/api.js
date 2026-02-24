// ── UPDATE THESE URLs AS NEEDED ──
const CONVERT_URL = 'https://zajnpqojed.execute-api.us-east-1.amazonaws.com/prod/convert';
const MATCH_URL = 'https://zajnpqojed.execute-api.us-east-1.amazonaws.com/prod/match';
export const PREDICT_URL = 'https://zajnpqojed.execute-api.us-east-1.amazonaws.com/prod/predict';
export const TRENDS_URL = 'https://zajnpqojed.execute-api.us-east-1.amazonaws.com/prod/predict/growth';

const NGROK_HEADERS = { 'ngrok-skip-browser-warning': 'true' };

function withNgrokHeaders(url, headers = {}) {
  if (url.includes('ngrok')) {
    return { ...headers, ...NGROK_HEADERS };
  }
  return headers;
}

async function parseJsonResponse(res, label) {
  if (!res.ok) {
    const text = await res.text();
    const snippet = text ? text.slice(0, 200) : 'empty response';
    throw new Error(`${label} failed: ${res.status} ${res.statusText} - ${snippet}`);
  }

  const contentType = res.headers.get('content-type') || '';
  if (contentType.includes('application/json')) {
    return res.json();
  }

  const text = await res.text();
  const snippet = text ? text.slice(0, 200) : 'empty response';
  throw new Error(`${label} expected JSON but got ${contentType || 'unknown content-type'} - ${snippet}`);
}

const DATASET_COLORS = ['#10b981', '#eab308', '#a78bfa', '#22d3ee'];

// Each entry: { data, color, filename }
let datasets = [];

// Keep the original reference file so we can resend it to /match
let referenceFile = null;

function filterDefects(data) {
  return {
    ...data,
    anomalies: data.anomalies.filter(a => a.type !== 'cluster'),
  };
}

function mergeDatasets() {
  if (datasets.length === 0) return null;

  const base = datasets[0].data;
  const allAnomalies = [];

  for (const ds of datasets) {
    for (const a of (ds.data.anomalies || [])) {
      allAnomalies.push({ ...a, ringColor: ds.color });
    }
  }

  // Use the longest pipeline across all datasets
  const maxLength = Math.max(
    ...datasets.map(ds => ds.data.project?.pipeline_length_ft || 0)
  );

  return {
    ...base,
    project: { ...base.project, pipeline_length_ft: maxLength || base.project?.pipeline_length_ft },
    anomalies: allAnomalies,
    datasets: datasets.map(ds => ({ color: ds.color, filename: ds.filename })),
  };
}

export async function getPipelineData() {
  const merged = mergeDatasets();
  if (!merged) return null;
  return filterDefects(merged);
}

export async function uploadReference(file) {
  const form = new FormData();
  form.append('file', file);
  const res = await fetch(CONVERT_URL, { method: 'POST', body: form, headers: withNgrokHeaders(CONVERT_URL) });
  const json = await parseJsonResponse(res, 'Upload');
  referenceFile = file;
  datasets = [{ data: json, color: DATASET_COLORS[0], filename: file.name }];
  return { status: 'success', filename: file.name };
}

export async function uploadComparison(file) {
  return addDataset(file);
}

export function loadDemoData() {
  referenceFile = null;
  datasets = [
    { data: demoReferenceData, color: DATASET_COLORS[0], filename: 'Demo Reference 2015' },
    { data: demoComparisonData, color: DATASET_COLORS[1], filename: 'Demo Comparison 2022' },
  ];
}

export async function addDataset(file) {
  if (!referenceFile) throw new Error('No reference file in memory');

  const form = new FormData();
  form.append('run1_file', referenceFile);
  form.append('run2_file', file);

  const res = await fetch(MATCH_URL, { method: 'POST', body: form, headers: withNgrokHeaders(MATCH_URL) });
  const json = await parseJsonResponse(res, 'Match');

  const colorIdx = datasets.length % DATASET_COLORS.length;
  datasets.push({ data: json, color: DATASET_COLORS[colorIdx], filename: file.name, file });
  return { status: 'success', filename: file.name };
}

export function getHeadersForUrl(url, headers = {}) {
  return withNgrokHeaders(url, headers);
}


// Expose stored files so other pages can send them
export function getReferenceFile() {
  return referenceFile;
}

export function getComparisonFile() {
  return datasets.length > 1 ? datasets[1].file : null;
}

export function getDatasetColors() {
  return datasets.map(ds => ({ color: ds.color, filename: ds.filename }));
}

export async function downloadAligned(datasetId) {
  window.open(`/api/dataset/${datasetId}/download/aligned`);
}

export async function downloadReport(datasetId) {
  window.open(`/api/dataset/${datasetId}/download/report`);
}
import { demoReferenceData, demoComparisonData } from '../data/demoData';
