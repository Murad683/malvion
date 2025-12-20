import { Link } from 'react-router-dom';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { CheckCircle2, ArrowRight } from 'lucide-react';

const plans = [
  {
    name: 'Pilot',
    description: 'Perfect for evaluating Malvion',
    price: 'Contact Us',
    period: '',
    features: [
      'Up to 100 analyses/month',
      '2 analyst seats',
      'Core sandbox features',
      'Basic reporting',
      'Email support',
    ],
    cta: 'Start Pilot',
    popular: false,
  },
  {
    name: 'Team',
    description: 'For growing security teams',
    price: 'Contact Us',
    period: '',
    features: [
      'Up to 1,000 analyses/month',
      '10 analyst seats',
      'All sandbox features',
      'Advanced reporting & API',
      'Priority support',
      'Custom integrations',
    ],
    cta: 'Get Started',
    popular: true,
  },
  {
    name: 'Enterprise',
    description: 'For large-scale operations',
    price: 'Custom',
    period: '',
    features: [
      'Unlimited analyses',
      'Unlimited seats',
      'Full platform access',
      'On-premise deployment',
      'Dedicated support',
      'Custom development',
      'SLA guarantees',
    ],
    cta: 'Contact Sales',
    popular: false,
  },
];

const faqs = [
  {
    q: 'How does on-premise deployment work?',
    a: 'Malvion runs entirely on your infrastructure. We provide container images and deployment scripts for common environments.',
  },
  {
    q: 'What file types can Malvion analyze?',
    a: 'We support executables (PE, ELF, Mach-O), documents (PDF, Office), scripts, archives, and more.',
  },
  {
    q: 'Do you offer a free trial?',
    a: 'Yes, we offer a pilot program for qualified organizations to evaluate the platform.',
  },
];

export default function PricingPage() {
  return (
    <div>
      {/* Hero */}
      <section className="py-20 md:py-28 relative">
        <div className="absolute inset-0 bg-gradient-to-b from-primary/5 via-transparent to-transparent" />
        <div className="container mx-auto px-6 relative">
          <div className="max-w-3xl mx-auto text-center">
            <h1 className="text-4xl md:text-5xl font-bold mb-6">
              Simple, Transparent Pricing
            </h1>
            <p className="text-xl text-muted-foreground">
              Choose the plan that fits your team's needs. All plans include core analysis capabilities.
            </p>
          </div>
        </div>
      </section>

      {/* Pricing Cards */}
      <section className="py-20">
        <div className="container mx-auto px-6">
          <div className="grid md:grid-cols-3 gap-8 max-w-5xl mx-auto">
            {plans.map((plan) => (
              <Card
                key={plan.name}
                variant={plan.popular ? 'elevated' : 'default'}
                className={`relative ${plan.popular ? 'border-primary/50' : ''}`}
              >
                {plan.popular && (
                  <div className="absolute -top-3 left-1/2 -translate-x-1/2">
                    <Badge variant="default">Most Popular</Badge>
                  </div>
                )}
                <CardHeader className="text-center pb-4">
                  <CardTitle className="text-2xl">{plan.name}</CardTitle>
                  <CardDescription>{plan.description}</CardDescription>
                  <div className="mt-4">
                    <span className="text-4xl font-bold">{plan.price}</span>
                    {plan.period && (
                      <span className="text-muted-foreground">{plan.period}</span>
                    )}
                  </div>
                </CardHeader>
                <CardContent>
                  <ul className="space-y-3 mb-6">
                    {plan.features.map((feature) => (
                      <li key={feature} className="flex items-center gap-3">
                        <CheckCircle2 className="w-4 h-4 text-primary flex-shrink-0" />
                        <span className="text-sm">{feature}</span>
                      </li>
                    ))}
                  </ul>
                  <Link to="/contact">
                    <Button
                      variant={plan.popular ? 'hero' : 'outline'}
                      className="w-full"
                    >
                      {plan.cta}
                    </Button>
                  </Link>
                </CardContent>
              </Card>
            ))}
          </div>
        </div>
      </section>

      {/* FAQ */}
      <section className="py-20 bg-card/50">
        <div className="container mx-auto px-6">
          <div className="max-w-2xl mx-auto">
            <h2 className="text-3xl font-bold mb-8 text-center">
              Frequently Asked Questions
            </h2>
            <div className="space-y-6">
              {faqs.map((faq) => (
                <Card key={faq.q} variant="default">
                  <CardContent className="p-6">
                    <h3 className="font-semibold mb-2">{faq.q}</h3>
                    <p className="text-sm text-muted-foreground">{faq.a}</p>
                  </CardContent>
                </Card>
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* CTA */}
      <section className="py-20">
        <div className="container mx-auto px-6">
          <div className="max-w-3xl mx-auto text-center">
            <h2 className="text-3xl font-bold mb-4">
              Need a Custom Solution?
            </h2>
            <p className="text-muted-foreground text-lg mb-8">
              Contact us to discuss enterprise pricing and custom deployment options.
            </p>
            <Link to="/contact">
              <Button variant="hero" size="lg">
                Contact Sales
                <ArrowRight className="w-4 h-4 ml-2" />
              </Button>
            </Link>
          </div>
        </div>
      </section>
    </div>
  );
}
