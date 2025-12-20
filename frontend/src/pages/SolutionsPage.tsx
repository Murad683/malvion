import { Link } from 'react-router-dom';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import {
  Mail,
  Monitor,
  AlertTriangle,
  ArrowRight,
  Clock,
  TrendingDown,
  Shield,
} from 'lucide-react';

const useCases = [
  {
    icon: Mail,
    title: 'Email Attachment Analysis',
    description: 'Automatically analyze email attachments before they reach end users. Integrate with your email gateway for seamless protection.',
    benefits: [
      'Block malicious attachments in real-time',
      'Reduce phishing success rates',
      'Protect users from zero-day threats',
    ],
  },
  {
    icon: Monitor,
    title: 'SOC Triage Acceleration',
    description: 'Give your analysts the power to quickly assess suspicious files during incident response without manual reverse engineering.',
    benefits: [
      'Reduce mean time to detection (MTTD)',
      'Standardize analysis workflows',
      'Free analysts for strategic work',
    ],
  },
  {
    icon: AlertTriangle,
    title: 'Endpoint File Investigation',
    description: 'When EDR alerts on suspicious activity, submit the file for deep analysis to understand the full scope of the threat.',
    benefits: [
      'Correlate EDR alerts with behavior data',
      'Extract IOCs for blocking rules',
      'Build threat intelligence from incidents',
    ],
  },
];

const comparison = {
  before: [
    'Hours of manual analysis per sample',
    'Inconsistent methodology across analysts',
    'Limited visibility into behavior',
    'High backlog of uninvestigated alerts',
  ],
  after: [
    'Minutes to comprehensive results',
    'Standardized, repeatable analysis',
    'Full behavior and network visibility',
    'Automated triage and prioritization',
  ],
};

export default function SolutionsPage() {
  return (
    <div>
      {/* Hero */}
      <section className="py-20 md:py-28 relative">
        <div className="absolute inset-0 bg-gradient-to-b from-primary/5 via-transparent to-transparent" />
        <div className="container mx-auto px-6 relative">
          <div className="max-w-3xl mx-auto text-center">
            <h1 className="text-4xl md:text-5xl font-bold mb-6">
              Solutions for Every Security Challenge
            </h1>
            <p className="text-xl text-muted-foreground mb-8">
              From email security to incident response, Malvion adapts to your team's workflow and provides the analysis capabilities you need.
            </p>
          </div>
        </div>
      </section>

      {/* Use Cases */}
      <section className="py-20 bg-card/50">
        <div className="container mx-auto px-6">
          <div className="space-y-8">
            {useCases.map((useCase, index) => (
              <Card key={useCase.title} variant="default" className="overflow-hidden">
                <div className="grid md:grid-cols-2 gap-0">
                  <CardHeader className="p-8">
                    <div className="w-12 h-12 rounded-xl bg-primary/10 flex items-center justify-center mb-4">
                      <useCase.icon className="w-6 h-6 text-primary" />
                    </div>
                    <CardTitle className="text-2xl mb-4">{useCase.title}</CardTitle>
                    <p className="text-muted-foreground">{useCase.description}</p>
                  </CardHeader>
                  <CardContent className="p-8 bg-secondary/30">
                    <p className="text-sm font-medium text-muted-foreground mb-4">KEY BENEFITS</p>
                    <ul className="space-y-3">
                      {useCase.benefits.map((benefit) => (
                        <li key={benefit} className="flex items-center gap-3">
                          <div className="w-6 h-6 rounded-full bg-primary/10 flex items-center justify-center">
                            <ArrowRight className="w-3 h-3 text-primary" />
                          </div>
                          <span className="text-sm">{benefit}</span>
                        </li>
                      ))}
                    </ul>
                  </CardContent>
                </div>
              </Card>
            ))}
          </div>
        </div>
      </section>

      {/* Before/After */}
      <section className="py-20">
        <div className="container mx-auto px-6">
          <div className="text-center mb-16">
            <h2 className="text-3xl md:text-4xl font-bold mb-4">
              Transform Your Security Operations
            </h2>
            <p className="text-muted-foreground text-lg max-w-2xl mx-auto">
              See the difference Malvion makes in your day-to-day operations
            </p>
          </div>

          <div className="grid md:grid-cols-2 gap-8 max-w-4xl mx-auto">
            <Card variant="default" className="border-destructive/30">
              <CardHeader>
                <div className="flex items-center gap-2 text-destructive mb-4">
                  <Clock className="w-5 h-5" />
                  <span className="text-sm font-medium">BEFORE MALVION</span>
                </div>
                <CardTitle className="text-xl">Manual Analysis</CardTitle>
              </CardHeader>
              <CardContent>
                <ul className="space-y-3">
                  {comparison.before.map((item) => (
                    <li key={item} className="flex items-start gap-3">
                      <TrendingDown className="w-4 h-4 text-destructive mt-0.5" />
                      <span className="text-sm text-muted-foreground">{item}</span>
                    </li>
                  ))}
                </ul>
              </CardContent>
            </Card>

            <Card variant="default" className="border-success/30">
              <CardHeader>
                <div className="flex items-center gap-2 text-success mb-4">
                  <Shield className="w-5 h-5" />
                  <span className="text-sm font-medium">WITH MALVION</span>
                </div>
                <CardTitle className="text-xl">Automated Intelligence</CardTitle>
              </CardHeader>
              <CardContent>
                <ul className="space-y-3">
                  {comparison.after.map((item) => (
                    <li key={item} className="flex items-start gap-3">
                      <ArrowRight className="w-4 h-4 text-success mt-0.5" />
                      <span className="text-sm">{item}</span>
                    </li>
                  ))}
                </ul>
              </CardContent>
            </Card>
          </div>
        </div>
      </section>

      {/* CTA */}
      <section className="py-20 bg-card/50">
        <div className="container mx-auto px-6">
          <div className="max-w-3xl mx-auto text-center">
            <h2 className="text-3xl md:text-4xl font-bold mb-6">
              Find the Right Solution for Your Team
            </h2>
            <p className="text-muted-foreground text-lg mb-8">
              Let's discuss your specific security challenges and how Malvion can help.
            </p>
            <Link to="/contact">
              <Button variant="hero" size="lg">
                Talk to an Expert
                <ArrowRight className="w-4 h-4 ml-2" />
              </Button>
            </Link>
          </div>
        </div>
      </section>
    </div>
  );
}
