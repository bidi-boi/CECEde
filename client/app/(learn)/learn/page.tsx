import Link from "next/link";
import { getAllArticles } from "@/lib/learn";

export default function LearnIndexPage() {
  const articles = getAllArticles();

  return (
    <main className="mx-auto flex w-full max-w-3xl flex-1 flex-col gap-8 px-6 py-24">
      <div className="flex flex-col gap-2">
        <p className="text-sm font-medium uppercase tracking-wide text-zinc-500">
          Placeholder
        </p>
        <h1 className="text-3xl font-semibold">Learn</h1>
        <p className="text-zinc-600 dark:text-zinc-400">
          The real article lineup comes from CECEDE_CONSUMER_CONTENT_PLAN.md, a
          separate ongoing track. This page proves the MDX pipeline builds and
          renders end to end.
        </p>
      </div>
      <ul className="flex flex-col gap-6">
        {articles.map((article) => (
          <li key={article.slug} className="border-b border-zinc-200 pb-6 dark:border-zinc-800">
            <Link href={`/learn/${article.slug}`} className="text-lg font-medium underline">
              {article.title}
            </Link>
            <p className="text-sm text-zinc-500">
              {article.date} · {article.pillar}
            </p>
          </li>
        ))}
      </ul>
    </main>
  );
}
