import Link from 'next/link';
import { appDescription, appName } from '@/lib/shared';
import { Wordmark } from '@/components/wordmark';

const principles = [
  {
    title: 'Privacy by design',
    description:
      'No tracking, no cookies, no user profiles. Autonomy is the default — not an opt-in.',
  },
  {
    title: 'Open source',
    description:
      'Built in the open on Codeberg. Transparent code, community-driven development under the Oxiverse Community License.',
  },
  {
    title: 'A 7-year vision',
    description:
      'A long-term roadmap toward a self-sustaining universe of interconnected digital experiences.',
  },
];

const projects = [
  {
    title: 'IntentForge',
    description:
      'Privacy-first meta-search engine with VPN+Tor egress and BERT intent classification.',
    href: '/docs/intentforge',
  },
  {
    title: 'RAVANA',
    description:
      'Decoder-first ML cognitive architecture that learns continuously — no LLM.',
    href: '/docs/ravana',
  },
  {
    title: 'Add a project',
    description: 'How to add documentation for a new project — it takes a minute.',
    href: '/docs/adding-a-project',
  },
];

export default function HomePage() {
  return (
    <main className="flex flex-col items-center flex-1">
      {/* Hero */}
      <section className="flex flex-col items-center text-center gap-6 py-24 px-4 max-w-3xl w-full">
        <Wordmark className="h-10 w-auto" />
        <div>
          <h1 className="text-4xl font-bold tracking-tight sm:text-5xl">
            {appName}
          </h1>
          <p className="mt-4 text-lg text-fd-muted-foreground">{appDescription}</p>
        </div>
        <p className="max-w-xl text-sm text-fd-muted-foreground">
          Oxiverse is a 7-year mission to build an open, privacy-first universe of
          interconnected digital experiences — licensed under the Oxiverse
          Community License and developed in the open.
        </p>
        <div className="flex flex-row gap-3">
          <Link
            href="/docs"
            className="rounded-lg bg-fd-primary text-fd-primary-foreground px-4 py-2 text-sm font-medium"
          >
            Read the docs
          </Link>
          <Link
            href="/docs/adding-a-project"
            className="rounded-lg border px-4 py-2 text-sm font-medium"
          >
            Add a project
          </Link>
        </div>
      </section>

      {/* Principles */}
      <section className="w-full max-w-4xl px-4 pb-16">
        <h2 className="text-center text-2xl font-semibold tracking-tight mb-6">
          What Oxiverse stands for
        </h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {principles.map((p) => (
            <div key={p.title} className="rounded-xl border p-5">
              <h3 className="font-semibold">{p.title}</h3>
              <p className="mt-2 text-sm text-fd-muted-foreground">
                {p.description}
              </p>
            </div>
          ))}
        </div>
      </section>

      {/* Projects */}
      <section className="w-full max-w-4xl px-4 pb-24">
        <h2 className="text-center text-2xl font-semibold tracking-tight mb-6">
          Explore the ecosystem
        </h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {projects.map((feature) => (
            <Link
              key={feature.title}
              href={feature.href}
              className="rounded-xl border p-5 text-left transition-colors hover:border-fd-primary/50 hover:bg-fd-accent"
            >
              <h3 className="font-semibold">{feature.title}</h3>
              <p className="mt-2 text-sm text-fd-muted-foreground">
                {feature.description}
              </p>
            </Link>
          ))}
        </div>
      </section>
    </main>
  );
}
