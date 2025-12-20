import { Link } from 'react-router-dom';
import { Button } from '@/components/ui/button';
import { Card, CardContent } from '@/components/ui/card';
import {
  Shield,
  Upload,
  Cpu,
  FileSearch,
  FileText,
  Zap,
  Lock,
  Clock,
  ArrowRight,
  CheckCircle2,
} from 'lucide-react';

const steps = [
  {
    icon: Upload,
    title: 'Upload Sample',
    description: 'Submit suspicious files through our secure portal or API',
  },
  {
    icon: Cpu,
    title: 'Isolated Execution',
    description: 'Files run in a sandboxed environment with full behavior monitoring',
  },
  {
    icon: FileSearch,
    title: 'Deep Analysis',
    description: 'AI-powered detection examines file behavior, network activity, and artifacts',
  },
  {
    icon: FileText,
    title: 'Detailed Report',
    description: 'Receive comprehensive reports with IOCs, risk scores, and remediation guidance',
  },
];

const benefits = [
  {
    icon: Zap,
    title: 'Faster Triage',
    description: 'Reduce analysis time from hours to minutes with automated threat detection',
  },
  {
    icon: Lock,
    title: 'Local Control',
    description: 'Keep sensitive samples on-premise. No data leaves your infrastructure',
  },
  {
    icon: Clock,
    title: 'Analyst Time Savings',
    description: 'Free your SOC team to focus on critical threats, not routine analysis',
  },
];

const trustedBy = ['Fortune 500 Banks', 'Government Agencies', 'Tech Giants', 'Healthcare Leaders'];

export default function HomePage() {
  return (
    <div className="relative overflow-hidden">
      {/* Hero Section */}
      <section className="relative py-24 md:py-32">
        <div className="absolute inset-0 bg-gradient-to-b from-primary/5 via-transparent to-transparent" />
        <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[800px] h-[800px] rounded-full bg-primary/5 blur-3xl" />
        
        <div className="container mx-auto px-6 relative">
          <div className="max-w-4xl mx-auto text-center">
            <div className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-primary/10 text-primary text-sm font-medium mb-6 animate-fade-in">
              <Shield className="w-4 h-4" />
              Enterprise-Grade Malware Analysis
            </div>
            
            <h1 className="text-4xl md:text-6xl lg:text-7xl font-bold mb-6 animate-slide-up">
              Automate Threat Analysis.
              <span className="block gradient-text">Accelerate Response.</span>
            </h1>
            
            <p className="text-lg md:text-xl text-muted-foreground mb-8 max-w-2xl mx-auto animate-slide-up delay-100">
              Malvion provides SOC teams with a local, automated malware sandbox that analyzes suspicious files and delivers actionable intelligence in minutes.
            </p>
            
            <div className="flex flex-col sm:flex-row gap-4 justify-center animate-slide-up delay-200">
              <Link to="/contact">
                <Button variant="hero" size="xl">
                  Request Demo
                  <ArrowRight className="w-5 h-5 ml-2" />
                </Button>
              </Link>
              <Link to="/login">
                <Button variant="heroOutline" size="xl">
                  Try Analyst Portal
                </Button>
              </Link>
            </div>
          </div>
        </div>
      </section>

      {/* How It Works */}
      <section className="py-20 md:py-28">
        <div className="container mx-auto px-6">
          <div className="text-center mb-16">
            <h2 className="text-3xl md:text-4xl font-bold mb-4">How Malvion Works</h2>
            <p className="text-muted-foreground text-lg max-w-2xl mx-auto">
              From suspicious file to actionable intelligence in four simple steps
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
            {steps.map((step, index) => (
              <Card key={step.title} variant="interactive" className="relative group">
                <CardContent className="p-6">
                  <div className="w-12 h-12 rounded-xl bg-primary/10 flex items-center justify-center mb-4 group-hover:bg-primary/20 transition-colors">
                    <step.icon className="w-6 h-6 text-primary" />
                  </div>
                  <div className="absolute top-6 right-6 text-4xl font-bold text-muted/30">
                    {index + 1}
                  </div>
                  <h3 className="text-lg font-semibold mb-2">{step.title}</h3>
                  <p className="text-sm text-muted-foreground">{step.description}</p>
                </CardContent>
              </Card>
            ))}
          </div>
        </div>
      </section>

      {/* Benefits */}
      <section className="py-20 md:py-28 bg-card/50">
        <div className="container mx-auto px-6">
          <div className="grid lg:grid-cols-2 gap-12 items-center">
            <div>
              <h2 className="text-3xl md:text-4xl font-bold mb-6">
                Built for Security Teams That Need Speed and Control
              </h2>
              <p className="text-muted-foreground text-lg mb-8">
                Malvion is designed from the ground up for enterprise security operations. Run analyses locally, maintain data sovereignty, and get results you can trust.
              </p>
              
              <div className="space-y-6">
                {benefits.map((benefit) => (
                  <div key={benefit.title} className="flex gap-4">
                    <div className="w-10 h-10 rounded-lg bg-primary/10 flex items-center justify-center flex-shrink-0">
                      <benefit.icon className="w-5 h-5 text-primary" />
                    </div>
                    <div>
                      <h3 className="font-semibold mb-1">{benefit.title}</h3>
                      <p className="text-sm text-muted-foreground">{benefit.description}</p>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            <div className="relative">
              <Card variant="elevated" className="p-8">
                <div className="space-y-4">
                  <div className="flex items-center gap-3 pb-4 border-b border-border">
                    <div className="w-3 h-3 rounded-full bg-destructive" />
                    <div className="w-3 h-3 rounded-full bg-warning" />
                    <div className="w-3 h-3 rounded-full bg-success" />
                    <span className="text-sm text-muted-foreground ml-2">malvion-analysis.log</span>
                  </div>
                  <div className="font-mono text-sm space-y-2">
                    <p className="text-muted-foreground">[10:23:01] Sample received: invoice_q4.pdf.exe</p>
                    <p className="text-primary">[10:23:02] Starting sandbox execution...</p>
                    <p className="text-muted-foreground">[10:23:15] Behavior monitoring active</p>
                    <p className="text-warning">[10:23:18] Suspicious registry modification detected</p>
                    <p className="text-destructive">[10:23:22] C2 communication attempt blocked</p>
                    <p className="text-success">[10:23:45] Analysis complete → MALICIOUS (92/100)</p>
                  </div>
                </div>
              </Card>
              <div className="absolute -bottom-4 -right-4 -z-10 w-full h-full rounded-xl bg-primary/10 blur-xl" />
            </div>
          </div>
        </div>
      </section>

      {/* Trust Section */}
      <section className="py-16 border-y border-border">
        <div className="container mx-auto px-6">
          <p className="text-center text-sm text-muted-foreground mb-8">
            Trusted by security teams at leading organizations
          </p>
          <div className="flex flex-wrap justify-center gap-8 md:gap-16">
            {trustedBy.map((org) => (
              <span key={org} className="text-lg font-medium text-muted-foreground/60">
                {org}
              </span>
            ))}
          </div>
        </div>
      </section>

      {/* CTA Section */}
      <section className="py-20 md:py-28">
        <div className="container mx-auto px-6">
          <Card variant="gradient" className="p-8 md:p-12 text-center relative overflow-hidden">
            <div className="absolute inset-0 bg-gradient-to-r from-primary/10 via-transparent to-primary/10" />
            <div className="relative">
              <h2 className="text-3xl md:text-4xl font-bold mb-4">
                Ready to Transform Your Threat Analysis?
              </h2>
              <p className="text-muted-foreground text-lg mb-8 max-w-2xl mx-auto">
                Join the pilot program and see how Malvion can reduce your team's triage time by up to 80%.
              </p>
              <div className="flex flex-col sm:flex-row gap-4 justify-center">
                <Link to="/contact">
                  <Button variant="hero" size="lg">
                    Schedule a Demo
                    <ArrowRight className="w-4 h-4 ml-2" />
                  </Button>
                </Link>
                <Link to="/product">
                  <Button variant="outline" size="lg">
                    Learn More
                  </Button>
                </Link>
              </div>
            </div>
          </Card>
        </div>
      </section>
    </div>
  );
}
