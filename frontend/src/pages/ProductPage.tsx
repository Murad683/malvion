import { Link } from 'react-router-dom';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import {
  Shield,
  Server,
  Eye,
  Network,
  FileCode,
  BarChart3,
  Webhook,
  Lock,
  ArrowRight,
  CheckCircle2,
} from 'lucide-react';

const features = [
  {
    icon: Server,
    title: 'Isolated Sandbox Environment',
    description: 'Samples execute in fully isolated VMs with complete behavior monitoring. No risk to your production systems.',
  },
  {
    icon: Eye,
    title: 'Dynamic Behavior Analysis',
    description: 'Monitor file operations, registry changes, process creation, and memory manipulation in real-time.',
  },
  {
    icon: Network,
    title: 'Network Traffic Inspection',
    description: 'Capture and analyze all network communications including encrypted traffic, DNS queries, and C2 patterns.',
  },
  {
    icon: FileCode,
    title: 'Static & Dynamic Analysis',
    description: 'Combine static code analysis with dynamic execution for comprehensive threat detection.',
  },
  {
    icon: BarChart3,
    title: 'Actionable Reports',
    description: 'Structured reports with risk scores, IOCs, MITRE ATT&CK mapping, and clear remediation guidance.',
  },
  {
    icon: Webhook,
    title: 'API & Integrations',
    description: 'RESTful API for automation. Integrate with SIEM, SOAR, and ticketing systems.',
  },
];

const capabilities = [
  'Executable analysis (PE, ELF, Mach-O)',
  'Document analysis (PDF, Office, RTF)',
  'Script analysis (JS, VBS, PowerShell)',
  'Archive extraction and analysis',
  'URL and domain investigation',
  'Memory forensics and extraction',
  'YARA rule matching',
  'Custom detection rules',
];

export default function ProductPage() {
  return (
    <div>
      {/* Hero */}
      <section className="py-20 md:py-28 relative">
        <div className="absolute inset-0 bg-gradient-to-b from-primary/5 via-transparent to-transparent" />
        <div className="container mx-auto px-6 relative">
          <div className="max-w-3xl mx-auto text-center">
            <h1 className="text-4xl md:text-5xl font-bold mb-6">
              The Complete Malware Analysis Platform
            </h1>
            <p className="text-xl text-muted-foreground mb-8">
              Malvion combines advanced sandbox technology with AI-powered analysis to give your security team the tools they need to identify, understand, and respond to threats faster than ever.
            </p>
            <Link to="/contact">
              <Button variant="hero" size="lg">
                Request a Demo
                <ArrowRight className="w-4 h-4 ml-2" />
              </Button>
            </Link>
          </div>
        </div>
      </section>

      {/* Features Grid */}
      <section className="py-20 bg-card/50">
        <div className="container mx-auto px-6">
          <div className="text-center mb-16">
            <h2 className="text-3xl md:text-4xl font-bold mb-4">Platform Capabilities</h2>
            <p className="text-muted-foreground text-lg max-w-2xl mx-auto">
              Everything you need for comprehensive malware analysis in one unified platform
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {features.map((feature) => (
              <Card key={feature.title} variant="default" className="group hover:border-primary/30 transition-colors">
                <CardHeader>
                  <div className="w-12 h-12 rounded-xl bg-primary/10 flex items-center justify-center mb-4 group-hover:bg-primary/20 transition-colors">
                    <feature.icon className="w-6 h-6 text-primary" />
                  </div>
                  <CardTitle className="text-lg">{feature.title}</CardTitle>
                </CardHeader>
                <CardContent>
                  <p className="text-sm text-muted-foreground">{feature.description}</p>
                </CardContent>
              </Card>
            ))}
          </div>
        </div>
      </section>

      {/* Architecture */}
      <section className="py-20">
        <div className="container mx-auto px-6">
          <div className="grid lg:grid-cols-2 gap-12 items-center">
            <div>
              <h2 className="text-3xl md:text-4xl font-bold mb-6">
                Enterprise-Ready Architecture
              </h2>
              <p className="text-muted-foreground text-lg mb-8">
                Designed for on-premise deployment with support for high-throughput environments. Scale from a single analyst workstation to a full SOC infrastructure.
              </p>

              <div className="grid grid-cols-2 gap-4">
                {capabilities.map((cap) => (
                  <div key={cap} className="flex items-center gap-2">
                    <CheckCircle2 className="w-4 h-4 text-primary flex-shrink-0" />
                    <span className="text-sm">{cap}</span>
                  </div>
                ))}
              </div>
            </div>

            <div className="relative">
              <Card variant="elevated" className="p-6">
                <div className="space-y-4">
                  <div className="flex items-center gap-4 p-4 rounded-lg bg-secondary">
                    <Server className="w-8 h-8 text-primary" />
                    <div>
                      <p className="font-medium">Analysis Engine</p>
                      <p className="text-sm text-muted-foreground">Core sandbox orchestration</p>
                    </div>
                  </div>
                  <div className="grid grid-cols-2 gap-4">
                    <div className="p-4 rounded-lg bg-secondary">
                      <Eye className="w-6 h-6 text-primary mb-2" />
                      <p className="text-sm font-medium">Behavior Monitor</p>
                    </div>
                    <div className="p-4 rounded-lg bg-secondary">
                      <Network className="w-6 h-6 text-primary mb-2" />
                      <p className="text-sm font-medium">Network Capture</p>
                    </div>
                  </div>
                  <div className="flex items-center gap-4 p-4 rounded-lg bg-secondary">
                    <BarChart3 className="w-8 h-8 text-primary" />
                    <div>
                      <p className="font-medium">Reporting & API</p>
                      <p className="text-sm text-muted-foreground">Results delivery layer</p>
                    </div>
                  </div>
                </div>
              </Card>
            </div>
          </div>
        </div>
      </section>

      {/* Security */}
      <section className="py-20 bg-card/50">
        <div className="container mx-auto px-6">
          <div className="max-w-3xl mx-auto text-center">
            <div className="w-16 h-16 rounded-2xl bg-primary/10 flex items-center justify-center mx-auto mb-6">
              <Lock className="w-8 h-8 text-primary" />
            </div>
            <h2 className="text-3xl md:text-4xl font-bold mb-6">
              Your Data Never Leaves Your Control
            </h2>
            <p className="text-muted-foreground text-lg mb-8">
              Malvion is designed for organizations that need complete control over their security data. All analysis happens on your infrastructure with no external dependencies.
            </p>
            <Link to="/contact">
              <Button variant="hero" size="lg">
                Learn About Our Security Model
              </Button>
            </Link>
          </div>
        </div>
      </section>
    </div>
  );
}
