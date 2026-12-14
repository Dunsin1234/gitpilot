import Markdown from "react-markdown";
import remarkGfm from "remark-gfm";

export default function MarkdownResult({ children }: { children: string }) {
  return (
    <article className="markdown prose enter">
      <Markdown
        skipHtml
        remarkPlugins={[remarkGfm]}
        components={{
          img: ({ alt }) => <>{alt}</>,
          a: ({ href, children }) =>
            href && /^https?:\/\//i.test(href) ? (
              <a href={href} target="_blank" rel="noopener noreferrer">
                {children}
              </a>
            ) : (
              <>{children}</>
            ),
        }}
      >
        {children}
      </Markdown>
    </article>
  );
}
