import { useEffect, useState, FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { Search as SearchIcon, FileText, ClipboardList, Layers, CalendarCheck2, MessageSquare, Code2, FileQuestion, Sparkles } from 'lucide-react'
import { api, errMsg } from '../lib/api'
import { Card, Input, Badge, EmptyState } from '../components/ui/primitives'
import { useToast } from '../components/ui/Toast'

interface Result {
  type: string
  id: number
  title: string
  subtitle: string
  link: string
}

const typeMeta: Record<string, { label: string; icon: React.ReactNode; color: string }> = {
  document: { label: 'Document', icon: <FileText className="h-4 w-4" />, color: 'blue' },
  quiz: { label: 'Quiz', icon: <ClipboardList className="h-4 w-4" />, color: 'violet' },
  flashcard: { label: 'Flashcard', icon: <Layers className="h-4 w-4" />, color: 'amber' },
  task: { label: 'Task', icon: <CalendarCheck2 className="h-4 w-4" />, color: 'green' },
  conversation: { label: 'Tutor', icon: <MessageSquare className="h-4 w-4" />, color: 'blue' },
  coding: { label: 'Coding', icon: <Code2 className="h-4 w-4" />, color: 'green' },
  topic: { label: 'Topic', icon: <FileQuestion className="h-4 w-4" />, color: 'slate' },
}

export default function Search() {
  const { toast } = useToast()
  const [q, setQ] = useState('')
  const [results, setResults] = useState<Result[] | null>(null)
  const [searched, setSearched] = useState(false)

  const doSearch = async (e: FormEvent) => {
    e.preventDefault()
    if (!q.trim()) return
    setSearched(true)
    setResults(null)
    try {
      const r = await api.get('/search', { params: { q: q.trim() } })
      setResults(r.data)
    } catch (e) {
      toast(errMsg(e), 'error')
    }
  }

  return (
    <div className="max-w-2xl mx-auto space-y-4">
      <div>
        <h1 className="text-2xl font-bold">Search</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">Search across your documents, quizzes, flashcards, tasks and conversations.</p>
      </div>

      <form onSubmit={doSearch} className="relative">
        <SearchIcon className="absolute left-3.5 top-1/2 -translate-y-1/2 h-5 w-5 text-slate-400 pointer-events-none" />
        <Input
          value={q}
          onChange={(e) => setQ(e.target.value)}
          placeholder="e.g. recursion, SQL joins, chapter 3..."
          className="!pl-11 !py-3 !text-base"
          autoFocus
        />
      </form>

      {!searched && (
        <Card>
          <EmptyState
            icon={<Sparkles className="h-10 w-10" />}
            title="Search your study space"
            message="Type a topic or keyword to find documents, quizzes, flashcards, planner tasks and tutor conversations."
          />
        </Card>
      )}

      {searched && results === null && (
        <Card className="text-center text-sm text-slate-400 py-8">Searching...</Card>
      )}

      {results !== null && results.length === 0 && (
        <Card>
          <EmptyState icon={<SearchIcon className="h-10 w-10" />} title="No results" message={`Nothing found for "${q}". Try a different keyword.`} />
        </Card>
      )}

      {results !== null && results.length > 0 && (
        <div className="space-y-2">
          <div className="text-xs text-slate-400">{results.length} result{results.length > 1 ? 's' : ''}</div>
          {results.map((r, i) => {
            const meta = typeMeta[r.type] || { label: r.type, icon: <SearchIcon className="h-4 w-4" />, color: 'slate' }
            return (
              <Link
                key={i}
                to={r.link || `/documents/${r.id}`}
                className="card !p-4 block hover:shadow-pop transition"
              >
                <div className="flex items-start gap-3">
                  <div className="mt-0.5 shrink-0 text-brand-500">{meta.icon}</div>
                  <div className="flex-1 min-w-0">
                    <div className="text-sm font-medium truncate">{r.title}</div>
                    {r.subtitle && <div className="text-xs text-slate-400 mt-0.5 line-clamp-2">{r.subtitle}</div>}
                  </div>
                  <Badge color={meta.color}>{meta.label}</Badge>
                </div>
              </Link>
            )
          })}
        </div>
      )}
    </div>
  )
}
