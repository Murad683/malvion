import { Link } from 'react-router-dom';
import { Button } from '@/components/ui/button';
import { Card, CardContent } from '@/components/ui/card';
import { ArrowRight, Target, Users, Zap, Shield } from 'lucide-react';

const values = [
  {
    icon: Target,
    title: 'Mission-Driven',
    description: 'We believe every organization deserves access to enterprise-grade threat analysis.',
  },
  {
    icon: Zap,
    title: 'Speed & Accuracy',
    description: 'We prioritize both rapid analysis and reliable results in everything we build.',
  },
  {
    icon: Shield,
    title: 'Security First',
    description: 'We build products we would trust with our own most sensitive data.',
  },
  {
    icon: Users,
    title: 'User-Centric',
    description: 'We design for analysts, not just executives. Usability is non-negotiable.',
  },
];

const team = [
  {
    name: 'Murad Mammadov',
    role: 'CEO & Co-Founder',
    bio: 'Just Murad showing up again. He only leads building products that solve real problems.',
  },
  {
    name: 'Olaf Yunus Laitinen Imanov',
    role: 'CTO & Co-Founder',
    bio: 'DevSecOps. Previously built analysis tools at major security vendors.',
  },
  {
    name: 'Habib Mammadov',
    role: 'Backend Developer',
    bio: 'Backend developer with a passion for scalable systems and efficient code.',
  },
  {
    name: 'Nihad Aliyev',
    role: 'Frontend Developer',
    bio: 'Frontend developer focused on creating intuitive user experiences.',
  },
];

export default function AboutPage() {
  return (
    <div>
      {/* Hero */}
      <section className="py-20 md:py-28 relative">
        <div className="absolute inset-0 bg-gradient-to-b from-primary/5 via-transparent to-transparent" />
        <div className="container mx-auto px-6 relative">
          <div className="max-w-3xl mx-auto text-center">
            <h1 className="text-4xl md:text-5xl font-bold mb-6">
              Building the Future of Threat Analysis
            </h1>
            <p className="text-xl text-muted-foreground">
              Malvion was founded by security practitioners who experienced firsthand the challenges of malware analysis at scale. We're building the tools we wished we had.
            </p>
          </div>
        </div>
      </section>

      {/* Story */}
      <section className="py-20 bg-card/50">
        <div className="container mx-auto px-6">
          <div className="max-w-3xl mx-auto">
            <h2 className="text-3xl font-bold mb-6">Our Story</h2>
            <div className="prose prose-invert max-w-none space-y-4 text-muted-foreground">
              <p>
                Malvion was born from a simple frustration: why does analyzing a suspicious file still take hours of manual work in 2024?
              </p>
              <p>
                Our founders spent years in SOC environments, watching talented analysts spend 80% of their time on routine triage instead of hunting for sophisticated threats. They saw how cloud-based sandbox services raised data sovereignty concerns for regulated industries. They experienced the pain of stitching together disparate tools into something resembling a workflow.
              </p>
              <p>
                So they built Malvion, a unified platform that runs on your infrastructure, automates the tedious parts of analysis, and gives your team time back to focus on what matters.
              </p>
              <p>
                Today, we're in the final stages of our MVP and preparing for pilot tests with select partners. Our vision is ambitious: make enterprise-grade malware analysis accessible to every security team, regardless of size.
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* Values */}
      <section className="py-20">
        <div className="container mx-auto px-6">
          <div className="text-center mb-16">
            <h2 className="text-3xl font-bold mb-4">Our Values</h2>
            <p className="text-muted-foreground text-lg max-w-2xl mx-auto">
              The principles that guide how we build and operate
            </p>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
            {values.map((value) => (
              <Card key={value.title} variant="interactive">
                <CardContent className="p-6">
                  <div className="w-12 h-12 rounded-xl bg-primary/10 flex items-center justify-center mb-4">
                    <value.icon className="w-6 h-6 text-primary" />
                  </div>
                  <h3 className="font-semibold mb-2">{value.title}</h3>
                  <p className="text-sm text-muted-foreground">{value.description}</p>
                </CardContent>
              </Card>
            ))}
          </div>
        </div>
      </section>

      {/* Team */}
      <section className="py-20 bg-card/50">
        <div className="container mx-auto px-6">
          <div className="text-center mb-16">
            <h2 className="text-3xl font-bold mb-4">Leadership Team</h2>
            <p className="text-muted-foreground text-lg max-w-2xl mx-auto">
              Security practitioners building for security practitioners
            </p>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
            {team.map((member) => (
              <Card key={member.name} variant="default">
                <CardContent className="p-6 text-center">
                  <div className="w-20 h-20 rounded-full bg-secondary mx-auto mb-4 flex items-center justify-center">
                    <span className="text-2xl font-bold text-muted-foreground">
                      {member.name.split(' ').map(n => n[0]).join('')}
                    </span>
                  </div>
                  <h3 className="font-semibold">{member.name}</h3>
                  <p className="text-sm text-primary mb-2">{member.role}</p>
                  <p className="text-xs text-muted-foreground">{member.bio}</p>
                </CardContent>
              </Card>
            ))}
          </div>
        </div>
      </section>

      {/* CTA */}
      <section className="py-20">
        <div className="container mx-auto px-6">
          <div className="max-w-3xl mx-auto text-center">
            <h2 className="text-3xl font-bold mb-4">
              Join Us on the Journey
            </h2>
            <p className="text-muted-foreground text-lg mb-8">
              We're always looking for talented people who share our mission.
            </p>
            <div className="flex flex-col sm:flex-row gap-4 justify-center">
              <Link to="/contact">
                <Button variant="hero" size="lg">
                  Get in Touch
                  <ArrowRight className="w-4 h-4 ml-2" />
                </Button>
              </Link>
            </div>
          </div>
        </div>
      </section>
    </div>
  );
}
