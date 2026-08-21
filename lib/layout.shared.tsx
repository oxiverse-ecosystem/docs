import type { BaseLayoutProps } from 'fumadocs-ui/layouts/shared';
import { gitConfig } from './shared';
import { Wordmark } from '@/components/wordmark';

export function baseOptions(): BaseLayoutProps {
  return {
    nav: {
      // JSX supported
      title: (
        <span className="flex flex-row items-center gap-2">
          <img
            src="/oxiverse-logo.svg"
            alt="Oxiverse logo"
            className="h-8 w-auto rounded-lg"
          />
          <Wordmark className="h-5 w-auto" />
        </span>
      ),
    },
    githubUrl: `https://github.com/${gitConfig.user}/${gitConfig.repo}`,
  };
}
