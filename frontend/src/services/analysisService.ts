import { apiClient, API_BASE_URL } from './apiClient';

export type AnalysisStatus = 'PENDING' | 'RUNNING' | 'COMPLETED' | 'FAILED';
export type AnalysisVerdict = 'MALICIOUS' | 'SUSPICIOUS' | 'CLEAN' | 'UNKNOWN';
export type Priority = 'LOW' | 'MEDIUM' | 'HIGH';

export interface Analysis {
  id: string;
  fileName: string;
  fileHash: string;
  fileSize: number;
  sampleType: string;
  priority: Priority;
  status: AnalysisStatus;
  verdict?: AnalysisVerdict;
  riskScore?: number;
  submittedBy: string;
  submittedAt: string;
  completedAt?: string;
  duration?: number;
  description?: string;
  notes?: string;
}

export interface AnalysisDetail extends Analysis {
  summary: string;
  behaviors: Behavior[];
  networkActivity: NetworkActivity[];
  artifacts: Artifact[];
  iocs: IOC[];
  reasons?: string[];
  ruleScore?: number;
  aiScore?: number;
  riskLevel?: string;
}

export interface Behavior {
  id: string;
  type: 'file' | 'registry' | 'process' | 'network' | 'memory';
  action: string;
  target: string;
  severity: 'low' | 'medium' | 'high' | 'critical';
  timestamp: string;
}

export interface NetworkActivity {
  id: string;
  domain: string;
  ip: string;
  port: number;
  protocol: string;
  direction: 'inbound' | 'outbound';
  timestamp: string;
}

export interface Artifact {
  id: string;
  type: 'file' | 'registry' | 'memory';
  path: string;
  hash?: string;
}

export interface IOC {
  id: string;
  type: 'domain' | 'ip' | 'hash' | 'url' | 'email';
  value: string;
  confidence: number;
}

export interface CreateAnalysisData {
  file: File;
  sampleType: string;
  priority: Priority;
  description?: string;
}

export interface AnalysisFilters {
  status?: AnalysisStatus;
  verdict?: AnalysisVerdict;
  search?: string;
  startDate?: string;
  endDate?: string;
  page?: number;
  limit?: number;
}

export interface DashboardStats {
  totalAnalyses: number;
  maliciousCount: number;
  cleanCount: number;
  suspiciousCount: number;
  averageAnalysisTime: number;
  analysesPerDay: { date: string; count: number }[];
}

export interface ExportLinks {
  json: string | null;
  pdf: string | null;
  stix: string | null;
  gemini_summary: string | null;
}

interface BackendJob {
  job_id: string;
  filename?: string;
  mime?: string;
  size?: number;
  status?: string;
  final_score?: number;
  risk_level?: string;
  error_message?: string;
  created_at?: string;
  started_at?: string;
  finished_at?: string;
  sha256?: string;
}

const statusMap: Record<string, AnalysisStatus> = {
  queued: 'PENDING',
  running: 'RUNNING',
  success: 'COMPLETED',
  failed: 'FAILED',
};

const verdictFromRisk = (risk?: string): AnalysisVerdict => {
  if (!risk) return 'UNKNOWN';
  const upper = risk.toUpperCase();
  if (upper === 'LOW') return 'CLEAN';
  if (upper === 'MEDIUM') return 'SUSPICIOUS';
  if (upper === 'HIGH' || upper === 'CRITICAL') return 'MALICIOUS';
  return 'UNKNOWN';
};

const mapJobToAnalysis = (job: BackendJob): Analysis => {
  const status = statusMap[job.status || ''] || 'PENDING';
  const submittedAt = job.created_at || new Date().toISOString();
  const started = job.started_at ? new Date(job.started_at).getTime() : undefined;
  const finished = job.finished_at ? new Date(job.finished_at).getTime() : undefined;
  const duration = started && finished ? Math.max(0, Math.round((finished - started) / 1000)) : undefined;

  return {
    id: job.job_id,
    fileName: job.filename || 'unknown file',
    fileHash: job.sha256 || '',
    fileSize: job.size || 0,
    sampleType: job.mime || 'file',
    priority: 'MEDIUM',
    status,
    verdict: verdictFromRisk(job.risk_level),
    riskScore: job.final_score ?? undefined,
    submittedBy: 'System',
    submittedAt,
    completedAt: job.finished_at,
    duration,
    description: undefined,
    notes: undefined,
  };
};

const mapAnalysisDetail = (job: BackendJob, data: any): AnalysisDetail => {
  const base = mapJobToAnalysis(job);
  const summary =
    data?.gemini_summary?.executive_summary ||
    (Array.isArray(data?.reasons) ? data.reasons.join('; ') : '') ||
    'Analysis is running or no summary available yet.';

  return {
    ...base,
    ruleScore: data?.rule_score ?? data?.static?.static_score,
    aiScore: data?.ai_score,
    riskLevel: data?.risk_level,
    reasons: Array.isArray(data?.reasons) ? data.reasons : [],
    summary,
    behaviors: [],
    networkActivity: [],
    artifacts: [],
    iocs: [],
  };
};

export const analysisService = {
  async getAnalyses(filters?: AnalysisFilters): Promise<{ data: Analysis[]; total: number }> {
    const res = await apiClient.get<{ items: BackendJob[] }>('/jobs');
    let mapped = (res.items || []).map(mapJobToAnalysis);

    if (filters?.status) {
      mapped = mapped.filter((a) => a.status === filters.status);
    }
    if (filters?.verdict) {
      mapped = mapped.filter((a) => a.verdict === filters.verdict);
    }
    if (filters?.search) {
      const search = filters.search.toLowerCase();
      mapped = mapped.filter(
        (a) =>
          a.fileName.toLowerCase().includes(search) ||
          (a.submittedBy || '').toLowerCase().includes(search) ||
          (a.fileHash || '').toLowerCase().includes(search),
      );
    }

    return { data: mapped, total: mapped.length };
  },

  async getAnalysis(id: string): Promise<AnalysisDetail> {
    const data = await apiClient.get<any>('/analysis', { job_id: id });
    const meta: BackendJob = {
      job_id: id,
      filename: data?.job_metadata?.filename,
      mime: data?.job_metadata?.mime,
      size: data?.job_metadata?.size,
      status: data?.job_metadata?.status || data?.status,
      final_score: data?.final_score,
      risk_level: data?.risk_level,
      created_at: data?.job_metadata?.created_at,
      started_at: data?.job_metadata?.started_at,
      finished_at: data?.job_metadata?.finished_at,
      sha256: data?.job_metadata?.sha256,
    };

    return mapAnalysisDetail(meta, data);
  },

  async getExportLinks(id: string): Promise<ExportLinks> {
    const res = await apiClient.get<any>(`/results/${id}`);
    const base = API_BASE_URL.replace(/\/api\/?$/, '');
    const toUrl = (path?: string | null) => (path ? new URL(path, base).toString() : null);
    const endpoints = res?.endpoints || {};

    return {
      json: toUrl(endpoints.json),
      pdf: toUrl(endpoints.pdf),
      stix: toUrl(endpoints.stix),
      gemini_summary: toUrl(endpoints.gemini_summary),
    };
  },

  async createAnalysis(data: CreateAnalysisData): Promise<Analysis> {
    const payload: Record<string, string> = {};
    if (data.description) payload.description = data.description;

    const res = await apiClient.uploadFile<{ job_id: string; status: string }>('/upload', data.file, payload);
    const job = await apiClient.get<BackendJob>(`/jobs/${res.job_id}`);
    return mapJobToAnalysis(job);
  },

  async updateNotes(id: string, notes: string): Promise<void> {
    // Notes are not persisted on the backend yet; keep noop for UI compatibility
    console.info('Notes update requested for job', id, notes);
  },

  async getDashboardStats(): Promise<DashboardStats> {
    const { data } = await this.getAnalyses();
    const maliciousCount = data.filter((d) => d.verdict === 'MALICIOUS').length;
    const cleanCount = data.filter((d) => d.verdict === 'CLEAN').length;
    const suspiciousCount = data.filter((d) => d.verdict === 'SUSPICIOUS').length;
    const avgDuration =
      data
        .map((d) => d.duration || 0)
        .filter(Boolean)
        .reduce((a, b, _, arr) => a + b / (arr.length || 1), 0) || 0;

    // Simple count per day from submittedAt
    const dayCounts: Record<string, number> = {};
    data.forEach((d) => {
      const date = new Date(d.submittedAt).toISOString().slice(0, 10);
      dayCounts[date] = (dayCounts[date] || 0) + 1;
    });

    return {
      totalAnalyses: data.length,
      maliciousCount,
      cleanCount,
      suspiciousCount,
      averageAnalysisTime: avgDuration,
      analysesPerDay: Object.entries(dayCounts).map(([date, count]) => ({ date, count })),
    };
  },
};

export default analysisService;
