import { Wordmark } from "@/components/brand/Wordmark";
import { Container } from "@/components/layout/Container";

export function SiteFooter() {
  return (
    <footer className="border-t border-ink py-10">
      <Container className="grid gap-6 md:grid-cols-[3fr_8fr] md:gap-16">
        <Wordmark />
        <div className="text-sm text-ink-muted">
          <p>Answers from your company's own HR policies, with the source to check.</p>
          <p className="mt-4 font-mono text-xs">
            Zentrova Technologies, Aarav and Meera are fictional. Every policy on this page is
            sample data.
          </p>
        </div>
      </Container>
    </footer>
  );
}
