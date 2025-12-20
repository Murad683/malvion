import { useState, useEffect } from 'react';
import { useParams, Link } from 'react-router-dom';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Textarea } from '@/components/ui/textarea';
import { analysisService, AnalysisDetail, ExportLinks } from '@/services/analysisService';
import { ArrowLeft, FileText, Network, Bug, Shield, Download, FileJson, FileType } from 'lucide-react';

export default function AnalysisDetailPage() {
  const { id } = useParams<{ id: string }>();
  const [analysis, setAnalysis] = useState<AnalysisDetail | null>(null);
  const [notes, setNotes] = useState('');
  const [isLoading, setIsLoading] = useState(true);
  const [exportLinks, setExportLinks] = useState<ExportLinks | null>(null);
  const [isExportLoading, setIsExportLoading] = useState(false);

  useEffect(() => {
    if (id) {
      analysisService.getAnalysis(id).then((data) => {
        setAnalysis(data);
        setNotes(data.notes || '');
        setIsLoading(false);
      });
      setIsExportLoading(true);
      analysisService
        .getExportLinks(id)
        .then((links) => setExportLinks(links))
        .catch(() => setExportLinks(null))
        .finally(() => setIsExportLoading(false));
    }
  }, [id]);

  if (isLoading || !analysis) return <div className="p-8 flex items-center justify-center min-h-screen"><div className="w-8 h-8 border-4 border-primary border-t-transparent rounded-full animate-spin" /></div>;

  const verdictColors: Record<string, string> = { MALICIOUS: 'text-destructive', SUSPICIOUS: 'text-warning', CLEAN: 'text-success' };
  const openLink = (url: string | null | undefined) => url && window.open(url, '_blank', 'noopener');
  const riskLevelLabel = analysis.riskLevel || analysis.verdict || 'UNKNOWN';

  return (
    <div className="p-8 max-w-6xl mx-auto">
      <Link to="/app/analyses" className="inline-flex items-center gap-2 text-sm text-muted-foreground hover:text-foreground mb-6"><ArrowLeft className="w-4 h-4" />Back to Analyses</Link>

      {/* Header */}
      <Card className="mb-6">
        <CardContent className="p-6">
          <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
            <div>
              <h1 className="text-2xl font-bold mb-2 break-words">{analysis.fileName}</h1>
              <p className="text-xs text-muted-foreground font-mono break-all max-w-full">{analysis.fileHash}</p>
            </div>
            <div className="flex items-center gap-4">
              <Badge variant={analysis.status === 'COMPLETED' ? 'success' : 'running'}>{analysis.status}</Badge>
              {analysis.verdict && <span className={`text-2xl font-bold ${verdictColors[analysis.verdict]}`}>{analysis.verdict}</span>}
            </div>
          </div>
          {analysis.riskScore !== undefined && (
            <div className="mt-4"><p className="text-sm text-muted-foreground mb-2">Risk Score</p><div className="h-3 bg-secondary rounded-full overflow-hidden"><div className="h-full bg-gradient-to-r from-success via-warning to-destructive" style={{ width: `${analysis.riskScore}%` }} /></div><p className="text-right text-sm font-medium mt-1">{analysis.riskScore}/100</p></div>
          )}
        </CardContent>
      </Card>

      {/* Risk breakdown */}
      <Card className="mb-6">
        <CardHeader><CardTitle>Risk breakdown</CardTitle></CardHeader>
        <CardContent className="grid md:grid-cols-3 gap-4">
          <div className="p-4 rounded-lg bg-secondary/40">
            <p className="text-xs text-muted-foreground mb-1">Final score</p>
            <p className="text-2xl font-bold">{analysis.riskScore ?? '–'}/100</p>
            <p className="text-sm text-muted-foreground">{riskLevelLabel}</p>
          </div>
          <div className="p-4 rounded-lg bg-secondary/40">
            <p className="text-xs text-muted-foreground mb-1">Rule score</p>
            <p className="text-xl font-semibold">{analysis.ruleScore ?? '–'}</p>
          </div>
          <div className="p-4 rounded-lg bg-secondary/40">
            <p className="text-xs text-muted-foreground mb-1">AI score</p>
            <p className="text-xl font-semibold">{analysis.aiScore ?? '–'}</p>
          </div>
          <div className="md:col-span-3">
            <p className="text-xs text-muted-foreground mb-2">Niyə bu qərar:</p>
            {analysis.reasons && analysis.reasons.length > 0 ? (
              <ul className="list-disc list-inside space-y-1 text-sm text-muted-foreground">
                {analysis.reasons.map((r, i) => <li key={i}>{r}</li>)}
              </ul>
            ) : (
              <p className="text-sm text-muted-foreground">Detallı səbəb tapılmadı və ya analiz hələ hazırlanır.</p>
            )}
          </div>
        </CardContent>
      </Card>

      {/* Exports */}
      <Card className="mb-6">
        <CardHeader>
          <CardTitle className="flex items-center gap-2"><Download className="w-5 h-5" />Export Reports</CardTitle>
        </CardHeader>
        <CardContent>
          {isExportLoading ? (
            <div className="flex items-center gap-3 text-muted-foreground">
              <div className="w-5 h-5 border-2 border-primary border-t-transparent rounded-full animate-spin" />
              <span>Checking available exports...</span>
            </div>
          ) : analysis.status !== 'COMPLETED' ? (
            <p className="text-muted-foreground">Exports hazır deyil. Analiz tamamlandıqdan sonra JSON, PDF, STIX və AI xülasə fayllarını buradan endirə bilərsiniz.</p>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-3">
              <Button variant="outline" disabled={!exportLinks?.json} onClick={() => openLink(exportLinks?.json)} className="justify-start">
                <FileJson className="w-4 h-4 mr-2" /> JSON Result
              </Button>
              <Button variant="outline" disabled={!exportLinks?.pdf} onClick={() => openLink(exportLinks?.pdf)} className="justify-start">
                <FileText className="w-4 h-4 mr-2" /> PDF Report
              </Button>
              <Button variant="outline" disabled={!exportLinks?.stix} onClick={() => openLink(exportLinks?.stix)} className="justify-start">
                <FileType className="w-4 h-4 mr-2" /> STIX 2.1
              </Button>
              <Button variant="outline" disabled={!exportLinks?.gemini_summary} onClick={() => openLink(exportLinks?.gemini_summary)} className="justify-start">
                <FileText className="w-4 h-4 mr-2" /> AI Summary
              </Button>
            </div>
          )}
        </CardContent>
      </Card>

      <div className="grid lg:grid-cols-2 gap-6">
        {/* Summary */}
        <Card><CardHeader><CardTitle className="flex items-center gap-2"><FileText className="w-5 h-5" />Summary</CardTitle></CardHeader><CardContent><p className="text-muted-foreground">{analysis.summary || 'Analysis in progress...'}</p></CardContent></Card>

        {/* Behaviors */}
        <Card><CardHeader><CardTitle className="flex items-center gap-2"><Bug className="w-5 h-5" />Behaviors</CardTitle></CardHeader><CardContent>{analysis.behaviors.length === 0 ? <p className="text-muted-foreground">No suspicious behaviors detected</p> : <div className="space-y-2">{analysis.behaviors.slice(0, 5).map(b => <div key={b.id} className="p-3 rounded-lg bg-secondary/30 text-sm"><span className={`font-medium ${b.severity === 'critical' ? 'text-destructive' : b.severity === 'high' ? 'text-warning' : ''}`}>{b.action}</span><p className="text-muted-foreground text-xs mt-1">{b.target}</p></div>)}</div>}</CardContent></Card>

        {/* Network */}
        <Card><CardHeader><CardTitle className="flex items-center gap-2"><Network className="w-5 h-5" />Network Activity</CardTitle></CardHeader><CardContent>{analysis.networkActivity.length === 0 ? <p className="text-muted-foreground">No network activity detected</p> : <div className="space-y-2">{analysis.networkActivity.map(n => <div key={n.id} className="p-3 rounded-lg bg-secondary/30 text-sm"><span className="font-mono">{n.domain}</span><p className="text-muted-foreground text-xs">{n.ip}:{n.port} ({n.protocol})</p></div>)}</div>}</CardContent></Card>

        {/* IOCs */}
        <Card><CardHeader><CardTitle className="flex items-center gap-2"><Shield className="w-5 h-5" />IOCs</CardTitle></CardHeader><CardContent>{analysis.iocs.length === 0 ? <p className="text-muted-foreground">No IOCs extracted</p> : <div className="space-y-2">{analysis.iocs.map(i => <div key={i.id} className="flex items-center justify-between p-3 rounded-lg bg-secondary/30"><div><Badge variant="outline" className="text-xs mb-1">{i.type}</Badge><p className="font-mono text-sm">{i.value}</p></div><span className="text-sm text-muted-foreground">{i.confidence}%</span></div>)}</div>}</CardContent></Card>
      </div>

      {/* Notes */}
      <Card className="mt-6"><CardHeader><CardTitle>Analyst Notes</CardTitle></CardHeader><CardContent><Textarea placeholder="Add notes about this analysis..." rows={4} value={notes} onChange={(e) => setNotes(e.target.value)} /><Button className="mt-4" onClick={() => analysisService.updateNotes(analysis.id, notes)}>Save Notes</Button></CardContent></Card>
    </div>
  );
}
