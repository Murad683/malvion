import { useState, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { useToast } from '@/hooks/use-toast';
import { analysisService, Priority } from '@/services/analysisService';
import { Upload, FileUp, X } from 'lucide-react';

export default function UploadPage() {
  const [file, setFile] = useState<File | null>(null);
  const [sampleType, setSampleType] = useState('');
  const [priority, setPriority] = useState<Priority>('MEDIUM');
  const [description, setDescription] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [isDragging, setIsDragging] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const { toast } = useToast();
  const navigate = useNavigate();

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(false);
    const droppedFile = e.dataTransfer.files[0];
    if (droppedFile) setFile(droppedFile);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file || !sampleType) {
      toast({ title: 'Missing Information', description: 'Please select a file and sample type.', variant: 'destructive' });
      return;
    }
    const maxBytes = 10 * 1024 * 1024; // backend limit (10MB)
    if (file.size > maxBytes) {
      toast({ title: 'File too large', description: 'File size exceeds 10MB backend limit. Please choose a smaller file.', variant: 'destructive' });
      return;
    }
    setIsLoading(true);
    try {
      await analysisService.createAnalysis({ file, sampleType, priority, description });
      toast({ title: 'Analysis Started', description: 'Your sample has been submitted for analysis.' });
      navigate('/app/analyses');
    } catch (error) {
      const msg = error instanceof Error ? error.message : 'Please try again.';
      toast({ title: 'Upload Failed', description: msg, variant: 'destructive' });
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="p-8 max-w-2xl mx-auto">
      <div className="mb-8"><h1 className="text-3xl font-bold mb-2">Upload Sample</h1><p className="text-muted-foreground">Submit a suspicious file for analysis</p></div>
      
      <Card variant="elevated">
        <CardHeader><CardTitle>New Analysis</CardTitle><CardDescription>Upload a file to run in the Malvion sandbox</CardDescription></CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit} className="space-y-6">
            {/* Drop zone */}
            <div className={`border-2 border-dashed rounded-xl p-8 text-center transition-colors ${isDragging ? 'border-primary bg-primary/5' : 'border-border'} ${file ? 'bg-secondary/30' : ''}`} onDragOver={(e) => { e.preventDefault(); setIsDragging(true); }} onDragLeave={() => setIsDragging(false)} onDrop={handleDrop} onClick={() => fileInputRef.current?.click()}>
              <input ref={fileInputRef} type="file" className="hidden" onChange={(e) => e.target.files?.[0] && setFile(e.target.files[0])} />
              {file ? (
                <div className="flex items-center justify-center gap-4">
                  <FileUp className="w-8 h-8 text-primary" />
                  <div className="text-left"><p className="font-medium">{file.name}</p><p className="text-sm text-muted-foreground">{(file.size / 1024).toFixed(1)} KB</p></div>
                  <Button type="button" variant="ghost" size="icon" onClick={(e) => { e.stopPropagation(); setFile(null); }}><X className="w-4 h-4" /></Button>
                </div>
              ) : (
                <><Upload className="w-12 h-12 text-muted-foreground mx-auto mb-4" /><p className="font-medium mb-1">Drop file here or click to browse</p><p className="text-sm text-muted-foreground">Maximum file size: 10MB</p></>
              )}
            </div>

            <div className="grid md:grid-cols-2 gap-4">
              <div className="space-y-2"><Label>Sample Type *</Label><Select value={sampleType} onValueChange={setSampleType}><SelectTrigger><SelectValue placeholder="Select type" /></SelectTrigger><SelectContent><SelectItem value="Email attachment">Email attachment</SelectItem><SelectItem value="Endpoint file">Endpoint file</SelectItem><SelectItem value="Downloaded file">Downloaded file</SelectItem><SelectItem value="Other">Other</SelectItem></SelectContent></Select></div>
              <div className="space-y-2"><Label>Priority</Label><Select value={priority} onValueChange={(v) => setPriority(v as Priority)}><SelectTrigger><SelectValue /></SelectTrigger><SelectContent><SelectItem value="LOW">Low</SelectItem><SelectItem value="MEDIUM">Medium</SelectItem><SelectItem value="HIGH">High</SelectItem></SelectContent></Select></div>
            </div>

            <div className="space-y-2"><Label>Description (optional)</Label><Textarea placeholder="Add context about this sample..." rows={3} value={description} onChange={(e) => setDescription(e.target.value)} /></div>

            <Button type="submit" variant="hero" className="w-full" disabled={isLoading}>{isLoading ? 'Uploading...' : 'Run Analysis'}</Button>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}
