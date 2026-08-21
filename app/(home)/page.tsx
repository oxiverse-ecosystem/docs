import Link from 'next/link';
import { appDescription, appName } from '@/lib/shared';

const features = [
  {
    title: 'All projects',
    description: 'Documentation for every Oxiverse project, organised in one place.',
    href: '/docs',
  },
  {
    title: 'IntentForge',
    description: 'Privacy-first meta-search engine with VPN+Tor egress and BERT intent classification.',
    href: '/docs/intentforge',
  },
  {
    title: 'Add a project',
    description: 'How to add documentation for a new project — it takes a minute.',
    href: '/docs/adding-a-project',
  },
];

export default function HomePage() {
  return (
    <main className="flex flex-col items-center text-center flex-1">
      <div className="flex flex-col items-center gap-6 py-24 max-w-2xl px-4">
        <img
          src="/oxiverse-logo.svg"
          alt="Oxiverse logo"
          className="h-20 w-auto rounded-xl"
        />
        <div>
          <h1 className="text-4xl font-bold tracking-tight">
            Welcome to {appName}
          </h1>
          <p className="mt-4 text-lg text-fd-muted-foreground">{appDescription}</p>
        </div>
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
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 max-w-4xl w-full px-4 pb-24">
        {features.map((feature) => (
          <Link
            key={feature.title}
            href={feature.href}
            className="rounded-xl border p-5 text-left transition-colors hover:border-fd-primary/50 hover:bg-fd-accent"
          >
            <h2 className="font-semibold">{feature.title}</h2>
            <p className="mt-2 text-sm text-fd-muted-foreground">
              {feature.description}
            </p>
          </Link>
        ))}
      </div>
    </main>
  );
}
