import { useEffect, useState, FormEvent } from 'react'
import { Link, useParams } from 'react-router-dom'
import { ArrowLeft, Send, Sparkles, FileText, CheckCircle2, Loader2, AlertCircle, KeyRound } from 'lucide-react'
import { api, errMsg } from '../lib/api'
import { Button, Card, Badge, Textarea, Select, Field, EmptyState, Skeleton } from '../components/ui/primitives'
import { useToast } from '../components/ui/Toast'

interface Doc {
  id: number
  original_name: string
  file_type: string
  size_bytes: number
  status: string
  page_count: number
  summary: string
  key_concepts: string[]
  error: string
  created_at: string
}

interface Source {
  document_id: number
  filename: string
  page_number: number
  snippet: string
}

const styles = [
  { value: 'quick', label: 'Quick summary' },
  { value: 'detailed', label: 'Detailed summary' },
  { value: 'key_concepts', label: 'Key concepts' },
  { value: 'definitions', label: 'Important definitions' },
  { value: 'formulas', label: 'Important formulas' },
  { value: 'exam_notes', label: 'Exam-focused notes' },
]

export default function DocumentDetail() {
  const { id } = useParams()
  const { toast } = useToast()
  const [doc, setDoc] = useState<Doc | null>(null)
  const [q, setQ] = useState('')
  const [answer, setAnswer] = useState('')
  const [sources, setSources] = useState<Source[]>([])
  const [asking, setAsking] = useState(false)
  const [style, setStyle] = useState('quick')
  const [summary, setSummary] = useState('')
  const [summaryConcepts, setSummaryConcepts] = useState<string[]>([])
  const [summarizing, setSummarizing] = useState(false)

  const load = () =>
    api.get(`/documents/${id}`).then((r) => setDoc(r.data)).catch((e) => toast(errMsg(e), 'error'))

  useEffect(() => { load() }, [id])

  const ask = async (e: FormEvent) => {
    e.preventDefault()
    if (!q.trim() || asking) return
    setAsking(true)
    setSources([])
    setAnswer('')
    try {
      const r = await api.post(`/documents/${id}/ask`, { question: q })
      setAnswer(r.data.answer)
      setSources(r.data.sources || [])
    } catch (err) {
      toast(errMsg(err), 'error')
    } finally {
      setAsking(false)
    }
  }

  const summarize = async () => {
    if (summarizing) return
    setSummarizing(true)
    try {
      const r = await api.post(`/documents/${id}/summary`, { style })
      setSummary(r.data.summary)
      setSummaryConcepts(r.data.key_concepts || [])
      toast('Summary generated.', 'success')
      await load()
    } catch (err) {
      toast(errMsg(err), 'error')
    } finally {
      setSummarizing(false)
    }
  }

  if (!doc) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-8 w-64" />
        <div className="grid gap-4 lg:grid-cols-2">
          <Skeleton className="h-72" />
          <Skeleton className="h-72" />
        </div>
      </div>
    )
  }

  const ready = doc.status === 'ready'

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center gap-3">
        <Link to="/documents" className="btn-ghost !px-2"><ArrowLeft className="h-4 w-4" /></Link>
        <div className="flex-1 min-w-0">
          <h1 className="text-xl font-bold truncate">{doc.original_name}</h1>
          <p className="text-xs text-slate-400 mt-0.5">
            {doc.file_type.toUpperCase()} · {(doc.size_bytes / 1024).toFixed(0)} KB · {doc.page_count} pages
          </p>
        </div>
        {doc.status === 'ready' && <Badge color="green"><CheckCircle2 className="h-3 w-3" /> Ready</Badge>}
        {doc.status === 'processing' && <Badge color="amber"><Loader2 className="h-3 w-3 animate-spin" /> Processing</Badge>}
        {doc.status === 'failed' && <Badge color="red"><AlertCircle className="h-3 w-3" /> Failed</Badge>}
      </div>

      {!ready && (
        <Card className="bg-amber-50/60 dark:bg-amber-500/5 border-amber-200 dark:border-amber-500/20">
          <div className="flex items-start gap-3">
            {doc.status === 'processing' ? (
              <Loader2 className="h-5 w-5 text-amber-500 animate-spin shrink-0" />
            ) : (
              <AlertCircle className="h-5 w-5 text-red-500 shrink-0" />
            )}
            <div className="text-sm">
              {doc.status === 'processing'
                ? 'This document is still being processed and indexed. It will be available shortly.'
                : `Processing failed: ${doc.error || 'unknown error'}. Please re-upload the file.`}
            </div>
          </div>
        </Card>
      )}

      <div className="grid gap-4 lg:grid-cols-2">
        <Card title="Ask my document">
          <form onSubmit={ask} className="space-y-3">
            <Textarea
              value={q}
              onChange={(e) => setQ(e.target.value)}
              placeholder="e.g. Explain the key points in chapter 3"
              rows={3}
              disabled={!ready}
            />
            <Button type="submit" loading={asking} disabled={!ready || !q.trim()}>
              <Send className="h-4 w-4" /> Ask
            </Button>
          </form>

          {asking && (
            <div className="mt-4 flex items-center gap-2 text-sm text-slate-400">
              <Loader2 className="h-4 w-4 animate-spin" /> Searching your document...
            </div>
          )}

          {answer && (
            <div className="mt-4 space-y-3">
              <div className="rounded-lg border p-4 text-sm whitespace-pre-wrap bg-slate-50 dark:bg-slate-800/50">{answer}</div>
              {sources.length > 0 && (
                <div className="space-y-2">
                  <div className="text-xs font-medium text-slate-400 flex items-center gap-1">
                    <KeyRound className="h-3.5 w-3.5" /> Sources
                  </div>
                  {sources.map((s, i) => (
                    <div key={i} className="rounded-lg border p-3">
                      <div className="text-xs font-medium flex items-center gap-1">
                        <FileText className="h-3 w-3" /> {s.filename} · page {s.page_number}
                      </div>
                      <p className="text-xs text-slate-500 dark:text-slate-400 mt-1 line-clamp-3">"{s.snippet}"</p>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </Card>

        <Card title="Generate summary">
          <div className="space-y-3">
            <Field label="Summary style">
              <Select value={style} onChange={(e) => setStyle(e.target.value)} disabled={!ready}>
                {styles.map((s) => <option key={s.value} value={s.value}>{s.label}</option>)}
              </Select>
            </Field>
            <Button onClick={summarize} loading={summarizing} disabled={!ready}>
              <Sparkles className="h-4 w-4" /> Generate summary
            </Button>
          </div>

          {(summary || doc.summary) && (
            <div className="mt-4 space-y-3">
              <div className="rounded-lg border p-4 text-sm whitespace-pre-wrap bg-slate-50 dark:bg-slate-800/50">
                {summary || doc.summary}
              </div>
              {summaryConcepts.length > 0 && (
                <div className="flex flex-wrap gap-1.5">
                  {summaryConcepts.map((c, i) => <Badge key={i} color="violet">{c}</Badge>)}
                </div>
              )}
            </div>
          )}

          {!summary && !doc.summary && (
            <EmptyState
              icon={<FileText className="h-8 w-8" />}
              title="No summary yet"
              message="Generate a quick summary of this document."
            />
          )}
        </Card>
      </div>

      <Card title="Saved summary & concepts">
        {doc.key_concepts.length > 0 && (
          <div className="flex flex-wrap gap-1.5 mb-3">
            {doc.key_concepts.map((c, i) => <Badge key={i} color="slate">{c}</Badge>)}
          </div>
        )}
        {doc.summary ? (
          <p className="text-sm whitespace-pre-wrap text-slate-600 dark:text-slate-300">{doc.summary}</p>
        ) : (
          <EmptyState title="No saved summary" message="Saved summaries will persist here for quick reference." />
        )}
      </Card>
    </div>
  )
}
