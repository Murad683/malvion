import { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { analysisService, DashboardStats, Analysis } from '@/services/analysisService';
import { Upload, FileSearch, AlertTriangle, ShieldCheck, Clock, TrendingUp } from 'lucide-react';

export default function DashboardPage() {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [recentAnalyses, setRecentAnalyses] = useState<Analysis[]>([]);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    const loadData = async () => {
      try {
        const [statsData, analysesData] = await Promise.all([
          analysisService.getDashboardStats(),
          analysisService.getAnalyses({ limit: 5 }),
        ]);
        setStats(statsData);
        setRecentAnalyses(analysesData.data.slice(0, 5));
      } finally {
        setIsLoading(false);
      }
    };
    loadData();
  }, []);

  if (isLoading) {
    return <div className="p-8 flex items-center justify-center"><div className="w-8 h-8 border-4 border-primary border-t-transparent rounded-full animate-spin" /></div>;
  }

  const getVerdictBadge = (verdict?: string) => {
    switch (verdict) {
      case 'MALICIOUS': return <Badge variant="malicious">Malicious</Badge>;
      case 'SUSPICIOUS': return <Badge variant="suspicious">Suspicious</Badge>;
      case 'CLEAN': return <Badge variant="clean">Clean</Badge>;
      default: return <Badge variant="pending">Pending</Badge>;
    }
  };

  return (
    <div className="p-4 md:p-8 space-y-6">
      <div className="flex flex-col gap-2">
        <h1 className="text-2xl md:text-3xl font-bold">Dashboard</h1>
        <p className="text-muted-foreground text-sm md:text-base">Overview of your malware analysis activity</p>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-3 md:gap-6">
        <Card><CardContent className="p-4 md:p-6"><div className="flex items-center gap-3 md:gap-4"><div className="w-10 h-10 md:w-12 md:h-12 rounded-xl bg-primary/10 flex items-center justify-center"><TrendingUp className="w-5 h-5 md:w-6 md:h-6 text-primary" /></div><div><p className="text-xs md:text-sm text-muted-foreground">Total Analyses (7d)</p><p className="text-xl md:text-2xl font-bold">{stats?.totalAnalyses}</p></div></div></CardContent></Card>
        <Card><CardContent className="p-4 md:p-6"><div className="flex items-center gap-3 md:gap-4"><div className="w-10 h-10 md:w-12 md:h-12 rounded-xl bg-destructive/10 flex items-center justify-center"><AlertTriangle className="w-5 h-5 md:w-6 md:h-6 text-destructive" /></div><div><p className="text-xs md:text-sm text-muted-foreground">Malicious</p><p className="text-xl md:text-2xl font-bold">{stats?.maliciousCount}</p></div></div></CardContent></Card>
        <Card><CardContent className="p-4 md:p-6"><div className="flex items-center gap-3 md:gap-4"><div className="w-10 h-10 md:w-12 md:h-12 rounded-xl bg-success/10 flex items-center justify-center"><ShieldCheck className="w-5 h-5 md:w-6 md:h-6 text-success" /></div><div><p className="text-xs md:text-sm text-muted-foreground">Clean</p><p className="text-xl md:text-2xl font-bold">{stats?.cleanCount}</p></div></div></CardContent></Card>
        <Card className="col-span-2 sm:col-span-1"><CardContent className="p-4 md:p-6"><div className="flex items-center gap-3 md:gap-4"><div className="w-10 h-10 md:w-12 md:h-12 rounded-xl bg-warning/10 flex items-center justify-center"><Clock className="w-5 h-5 md:w-6 md:h-6 text-warning" /></div><div><p className="text-xs md:text-sm text-muted-foreground">Avg. Time</p><p className="text-xl md:text-2xl font-bold">{Math.round((stats?.averageAnalysisTime || 0) / 60)}m</p></div></div></CardContent></Card>
      </div>

      {/* Quick Actions & Recent */}
      <div className="grid lg:grid-cols-3 gap-4 md:gap-6">
        <Card className="lg:col-span-2">
          <CardHeader><CardTitle>Recent Analyses</CardTitle></CardHeader>
          <CardContent>
            <div className="space-y-3">
              {recentAnalyses.map((analysis) => (
                <div key={analysis.id} className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 p-4 rounded-lg bg-secondary/30">
                  <div className="flex items-start sm:items-center gap-3">
                    <FileSearch className="w-5 h-5 text-muted-foreground mt-0.5" />
                    <div>
                      <p className="font-medium leading-tight break-words">{analysis.fileName}</p>
                      <p className="text-xs text-muted-foreground">{new Date(analysis.submittedAt).toLocaleString()}</p>
                    </div>
                  </div>
                  <div className="flex items-center gap-2 sm:gap-3">
                    {getVerdictBadge(analysis.verdict)}
                    <Link to={`/app/analyses/${analysis.id}`}><Button variant="ghost" size="sm" className="w-full sm:w-auto">View</Button></Link>
                  </div>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader><CardTitle>Quick Actions</CardTitle></CardHeader>
          <CardContent className="space-y-3">
            <Link to="/app/upload" className="block"><Button variant="hero" className="w-full justify-center"><Upload className="w-4 h-4 mr-2" />Upload New Sample</Button></Link>
            <Link to="/app/analyses" className="block"><Button variant="outline" className="w-full justify-center"><FileSearch className="w-4 h-4 mr-2" />View All Analyses</Button></Link>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
