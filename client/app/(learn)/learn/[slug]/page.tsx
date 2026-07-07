import type { ComponentType } from "react";
import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { getAllArticles, type ArticleFrontmatter } from "@/lib/learn";

type MDXModule = {
  default: ComponentType;
  frontmatter: ArticleFrontmatter;
};

export function generateStaticParams() {
  return getAllArticles().map((article) => ({ slug: article.slug }));
}

export const dynamicParams = false;

async function loadArticle(slug: string): Promise<MDXModule | undefined> {
  try {
    return (await import(`@/content/learn/${slug}.mdx`)) as MDXModule;
  } catch {
    return undefined;
  }
}

export async function generateMetadata({
  params,
}: {
  params: Promise<{ slug: string }>;
}): Promise<Metadata> {
  const { slug } = await params;
  const mod = await loadArticle(slug);
  if (!mod) return {};
  return { title: mod.frontmatter.title };
}

export default async function ArticlePage({
  params,
}: {
  params: Promise<{ slug: string }>;
}) {
  const { slug } = await params;
  const mod = await loadArticle(slug);
  if (!mod) notFound();

  const { default: Article, frontmatter } = mod;

  return (
    <main className="mx-auto flex w-full max-w-3xl flex-1 flex-col gap-6 px-6 py-24">
      <div className="flex flex-col gap-2">
        <p className="text-sm text-zinc-500">
          {frontmatter.date} · {frontmatter.pillar}
        </p>
        <h1 className="text-3xl font-semibold">{frontmatter.title}</h1>
      </div>
      <article>
        <Article />
      </article>
    </main>
  );
}
