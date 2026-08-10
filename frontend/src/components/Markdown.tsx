import { useState, memo, ReactNode } from 'react'
import ReactMarkdown, { Components } from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { Check, Copy } from 'lucide-react'

function CodeBlock({ language, children }: { language: string; children: ReactNode }) {
  const [copied, setCopied] = useState(false)
  const code = String(children ?? '').replace(/\n$/, '')
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(code)
      setCopied(true)
      setTimeout(() => setCopied(false), 1500)
    } catch {
      /* clipboard unavailable */
    }
  }
  return (
    <div className="my-3 overflow-hidden rounded-xl border border-slate-700 bg-slate-900 dark:bg-slate-950">
      <div className="flex items-center justify-between px-3 py-1.5 text-[11px] font-medium text-slate-300 bg-slate-800/80">
        <span>{language || 'text'}</span>
        <button onClick={copy} className="flex items-center gap-1 hover:text-white transition" title="Copy code">
          {copied ? <Check className="h-3.5 w-3.5 text-emerald-400" /> : <Copy className="h-3.5 w-3.5" />}
          {copied ? 'Copied' : 'Copy'}
        </button>
      </div>
      <pre className="p-3 overflow-x-auto text-[13px] leading-relaxed text-slate-100">
        <code className="font-mono">{code}</code>
      </pre>
    </div>
  )
}

const components: Components = {
  code({ className, children, ...props }) {
    const match = /language-(\w+)/.exec(className || '')
    if (match) {
      return <CodeBlock language={match[1]}>{children}</CodeBlock>
    }
    return (
      <code
        className="rounded bg-slate-200 dark:bg-slate-700 px-1.5 py-0.5 text-[0.85em] font-mono text-pink-600 dark:text-pink-300"
        {...props}
      >
        {children}
      </code>
    )
  },
  pre: ({ children }) => <>{children}</>,
  h1: ({ children }) => <h1 className="text-lg font-bold mt-3 mb-1">{children}</h1>,
  h2: ({ children }) => <h2 className="text-base font-bold mt-3 mb-1">{children}</h2>,
  h3: ({ children }) => <h3 className="text-sm font-semibold mt-3 mb-1">{children}</h3>,
  p: ({ children }) => <p className="my-2 leading-relaxed">{children}</p>,
  ul: ({ children }) => <ul className="list-disc pl-5 my-2 space-y-1">{children}</ul>,
  ol: ({ children }) => <ol className="list-decimal pl-5 my-2 space-y-1">{children}</ol>,
  li: ({ children }) => <li className="leading-relaxed">{children}</li>,
  a: ({ href, children }) => (
    <a href={href} target="_blank" rel="noreferrer" className="text-brand-600 dark:text-brand-400 underline hover:text-brand-700">
      {children}
    </a>
  ),
  blockquote: ({ children }) => (
    <blockquote className="my-2 border-l-4 border-brand-400 pl-3 text-slate-600 dark:text-slate-300 italic">
      {children}
    </blockquote>
  ),
  table: ({ children }) => (
    <div className="my-2 overflow-x-auto rounded-lg border">
      <table className="w-full text-sm border-collapse">{children}</table>
    </div>
  ),
  th: ({ children }) => <th className="border-b px-3 py-1.5 text-left text-xs font-semibold bg-slate-50 dark:bg-slate-800">{children}</th>,
  td: ({ children }) => <td className="border-b border-slate-100 dark:border-slate-800 px-3 py-1.5">{children}</td>,
  strong: ({ children }) => <strong className="font-semibold">{children}</strong>,
  hr: () => <hr className="my-3 border-slate-200 dark:border-slate-700" />,
}

export default memo(function Markdown({ content, className }: { content: string; className?: string }) {
  return (
    <div className={`text-[13.5px] text-slate-800 dark:text-slate-200 ${className || ''}`}>
      <ReactMarkdown remarkPlugins={[remarkGfm]} components={components}>
        {content}
      </ReactMarkdown>
    </div>
  )
})
