import { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Input } from '@/components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { analysisService, Analysis, AnalysisStatus, AnalysisVerdict } from '@/services/analysisService';
import { Search, FileSearch } from 'lucide-react';

export default function AnalysesListPage() {
  const [analyses, setAnalyses] = useState<Analysis[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState<string>('all');
  const [verdictFilter, setVerdictFilter] = useState<string>('all');

  useEffect(() => {
    const load = async () => {
      setIsLoading(true);
      const filters: any = {};
      if (statusFilter !== 'all') filters.status = statusFilter;
      if (verdictFilter !== 'all') filters.verdict = verdictFilter;
      if (search) filters.search = search;
      const data = await analysisService.getAnalyses(filters);
      setAnalyses(data.data);
      setIsLoading(false);
    };
    load();
  }, [search, statusFilter, verdictFilter]);

  const getStatusBadge = (status: AnalysisStatus) => {
    const variants: Record<AnalysisStatus, any> = { PENDING: 'pending', RUNNING: 'running', COMPLETED: 'success', FAILED: 'destructive' };
    return <Badge variant={variants[status]}>{status}</Badge>;
  };

  const getVerdictBadge = (verdict?: AnalysisVerdict) => {
    if (!verdict) return null;
    const variants: Record<AnalysisVerdict, any> = { MALICIOUS: 'malicious', SUSPICIOUS: 'suspicious', CLEAN: 'clean', UNKNOWN: 'pending' };
    return <Badge variant={variants[verdict]}>{verdict}</Badge>;
  };

  return (
    <div className="p-4 md:p-8">
      <div className="mb-6 md:mb-8 flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div><h1 className="text-2xl md:text-3xl font-bold mb-2">Analyses</h1><p className="text-muted-foreground text-sm md:text-base">View and manage all malware analyses</p></div>
        <Link to="/app/upload"><Button variant="hero">New Analysis</Button></Link>
      </div>

      <Card className="mb-4 md:mb-6">
        <CardContent className="p-4">
          <div className="flex flex-col md:flex-row gap-4">
            <div className="relative flex-1"><Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground" /><Input placeholder="Search by filename..." className="pl-10" value={search} onChange={(e) => setSearch(e.target.value)} /></div>
            <Select value={statusFilter} onValueChange={setStatusFilter}><SelectTrigger className="w-full md:w-40"><SelectValue placeholder="Status" /></SelectTrigger><SelectContent><SelectItem value="all">All Status</SelectItem><SelectItem value="PENDING">Pending</SelectItem><SelectItem value="RUNNING">Running</SelectItem><SelectItem value="COMPLETED">Completed</SelectItem><SelectItem value="FAILED">Failed</SelectItem></SelectContent></Select>
            <Select value={verdictFilter} onValueChange={setVerdictFilter}><SelectTrigger className="w-full md:w-40"><SelectValue placeholder="Verdict" /></SelectTrigger><SelectContent><SelectItem value="all">All Verdicts</SelectItem><SelectItem value="MALICIOUS">Malicious</SelectItem><SelectItem value="SUSPICIOUS">Suspicious</SelectItem><SelectItem value="CLEAN">Clean</SelectItem></SelectContent></Select>
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardContent className="p-0">
          {isLoading ? <div className="p-8 text-center"><div className="w-8 h-8 border-4 border-primary border-t-transparent rounded-full animate-spin mx-auto" /></div> : analyses.length === 0 ? <div className="p-12 text-center"><FileSearch className="w-12 h-12 text-muted-foreground mx-auto mb-4" /><p className="text-muted-foreground">No analyses found</p></div> : (
            <>
              {/* Mobile cards */}
              <div className="md:hidden space-y-3 p-4">
                {analyses.map((a) => (
                  <Link key={a.id} to={`/app/analyses/${a.id}`} className="block rounded-lg border border-border bg-card p-4 shadow-sm">
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <p className="font-semibold leading-tight break-words">{a.fileName}</p>
                        <p className="text-xs text-muted-foreground">{new Date(a.submittedAt).toLocaleString()}</p>
                      </div>
                      {getVerdictBadge(a.verdict)}
                    </div>
                    <div className="mt-3 flex flex-wrap gap-2 text-xs text-muted-foreground">
                      <div className="flex items-center gap-1">{getStatusBadge(a.status)}</div>
                      <Badge variant={a.priority === 'HIGH' ? 'destructive' : a.priority === 'MEDIUM' ? 'warning' : 'secondary'}>{a.priority}</Badge>
                    </div>
                  </Link>
                ))}
              </div>

              {/* Desktop table */}
              <div className="hidden md:block overflow-x-auto">
                <table className="w-full">
                  <thead><tr className="border-b border-border"><th className="text-left p-4 text-sm font-medium text-muted-foreground">File</th><th className="text-left p-4 text-sm font-medium text-muted-foreground">Status</th><th className="text-left p-4 text-sm font-medium text-muted-foreground">Verdict</th><th className="text-left p-4 text-sm font-medium text-muted-foreground">Submitted</th><th className="text-left p-4 text-sm font-medium text-muted-foreground">Priority</th><th className="p-4"></th></tr></thead>
                  <tbody>
                    {analyses.map((a) => (
                      <tr key={a.id} className="border-b border-border hover:bg-secondary/30">
                        <td className="p-4"><p className="font-medium">{a.fileName}</p><p className="text-xs text-muted-foreground">{a.submittedBy}</p></td>
                        <td className="p-4">{getStatusBadge(a.status)}</td>
                        <td className="p-4">{getVerdictBadge(a.verdict)}</td>
                        <td className="p-4 text-sm text-muted-foreground">{new Date(a.submittedAt).toLocaleString()}</td>
                        <td className="p-4"><Badge variant={a.priority === 'HIGH' ? 'destructive' : a.priority === 'MEDIUM' ? 'warning' : 'secondary'}>{a.priority}</Badge></td>
                        <td className="p-4"><Link to={`/app/analyses/${a.id}`}><Button variant="ghost" size="sm">View</Button></Link></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
