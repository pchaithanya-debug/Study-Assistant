import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Layers, Plus, RefreshCw, RotateCw, FileText, Trash2 } from 'lucide-react'
import { api, errMsg } from '../lib/api'
import { Button, Card, Badge, Field, Select, EmptyState, SkeletonCards } from '../components/ui/primitives'
import { useToast } from '../components/ui/Toast'

interface FC {
  id: number
  question: string
  answer: string
  source: string
  difficulty: string
  interval_days: number
  review_count: number
  next_review_at: string | null
  subject_id: number | null
  subject_name: string | null
}

interface Doc { id: number; original_name: string; status: string }

const ratings = [
  { value: 'again', label: 'Again', color: 'bg-red-600 hover:bg-red-700 text-white' },
  { value: 'hard', label: 'Hard', color: 'bg-amber-500 hover:bg-amber-600 text-white' },
  { value: 'good', label: 'Good', color: 'bg-brand-600 hover:bg-brand-700 text-white' },
  { value: 'easy', label: 'Easy', color: 'bg-emerald-600 hover:bg-emerald-700 text-white' },
]

const diffColor: Record<string, string> = { Easy: 'green', Medium: 'amber', Hard: 'red' }

export default function Flashcards() {
  const { toast } = useToast()
  const [due, setDue] = useState<FC[]>([])
  const [all, setAll] = useState<FC[]>([])
  const [view, setView] = useState<'due' | 'all'>('due')
  const [pos, setPos] = useState(0)
  const [flipped, setFlipped] = useState(false)
  const [docs, setDocs] = useState<Doc[]>([])
  const [docId, setDocId] = useState(0)
  const [count, setCount] = useState(10)
  const [busy, setBusy] = useState(false)
  const [loading, setLoading] = useState(true)

  const load = async () => {
    setLoading(true)
    try {
      const [d, a] = await Promise.all([api.get('/flashcards/due'), api.get('/flashcards')])
      setDue(d.data)
      setAll(a.data)
      setPos(0)
      setFlipped(false)
    } catch (e) {
      toast(errMsg(e), 'error')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load()
    api.get('/documents').then((r) => setDocs(r.data.filter((d: Doc) => d.status === 'ready'))).catch(() => {})
  }, [])

  const generate = async () => {
    if (!docId) return toast('Choose a document to generate from', 'error')
    setBusy(true)
    try {
      await api.post('/flashcards/generate', { document_id: docId, count })
      toast(`Generated ${count} flashcards!`, 'success')
      setDocId(0)
      await load()
      setView('due')
    } catch (e) {
      toast(errMsg(e), 'error')
    } finally {
      setBusy(false)
    }
  }

  const fromMistakes = async () => {
    setBusy(true)
    try {
      const r = await api.post('/flashcards/generate-from-mistakes')
      toast(`Created ${r.data.length} flashcards from quiz mistakes.`, 'success')
      await load()
      setView('due')
    } catch (e) {
      toast(errMsg(e), 'error')
    } finally {
      setBusy(false)
    }
  }

  const review = async (rating: string) => {
    const card = (view === 'due' ? due : all)[pos]
    if (!card) return
    try {
      await api.post(`/flashcards/${card.id}/review`, { rating })
      await load()
    } catch (e) {
      toast(errMsg(e), 'error')
    }
  }

  const delCard = async (card: FC) => {
    if (!window.confirm('Delete this flashcard?')) return
    try {
      await api.delete(`/flashcards/${card.id}`)
      await load()
    } catch (e) {
      toast(errMsg(e), 'error')
    }
  }

  const cards = view === 'due' ? due : all
  const card = cards[pos]
  const pct = cards.length ? ((pos + 1) / cards.length) * 100 : 0

  if (loading) return <SkeletonCards count={3} />

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold">Flashcards</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
            Spaced repetition schedules the perfect review time.
          </p>
        </div>
        <div className="flex gap-2">
          <Button variant={view === 'due' ? 'primary' : 'secondary'} onClick={() => { setView('due'); setPos(0); setFlipped(false) }}>
            Due now <Badge color="red" className="ml-1">{due.length}</Badge>
          </Button>
          <Button variant={view === 'all' ? 'primary' : 'secondary'} onClick={() => { setView('all'); setPos(0); setFlipped(false) }}>
            All {all.length}
          </Button>
        </div>
      </div>

      {cards.length === 0 ? (
        <Card>
          <EmptyState
            icon={<Layers className="h-10 w-10" />}
            title={view === 'due' ? 'Nothing due right now' : 'No flashcards yet'}
            message={
              view === 'due'
                ? 'Great job — all cards reviewed. Check back later or review all cards.'
                : 'Generate flashcards from your documents or quiz mistakes below.'
            }
            action={
              view === 'due' && all.length > 0 ? (
                <Button variant="secondary" onClick={() => { setView('all'); setPos(0); setFlipped(false) }}>
                  <Layers className="h-4 w-4" /> Review all cards
                </Button>
              ) : undefined
            }
          />
        </Card>
      ) : (
        <div className="max-w-xl mx-auto space-y-4">
          <div className="text-center text-xs text-slate-400">
            {view === 'due' ? 'Due now' : 'All cards'} · {pos + 1} of {cards.length}
          </div>
          <div className="h-1 w-full rounded-full bg-slate-200 dark:bg-slate-800 overflow-hidden">
            <div className="h-full bg-brand-500 transition-all" style={{ width: `${pct}%` }} />
          </div>

          <button
            onClick={() => setFlipped((f) => !f)}
            className="card w-full min-h-[240px] text-left cursor-pointer hover:shadow-pop transition flex flex-col justify-center group"
          >
            <div className="flex items-center justify-between mb-4">
              <div className="flex gap-1.5">
                <Badge color={diffColor[card.difficulty] || 'slate'}>{card.difficulty}</Badge>
                {card.subject_name && <Badge color="violet">{card.subject_name}</Badge>}
              </div>
              <span className="text-xs text-slate-400 flex items-center gap-1">
                <RotateCw className="h-3 w-3" /> {flipped ? 'Question' : 'Answer'}
              </span>
            </div>
            {!flipped ? (
              <div className="text-lg font-semibold text-center px-6">{card.question}</div>
            ) : (
              <div className="text-base text-center px-6 whitespace-pre-wrap">{card.answer}</div>
            )}
            <div className="text-center text-[11px] text-slate-400 mt-4">
              Click to {flipped ? 'see question' : 'reveal answer'} · reviewed {card.review_count}× · interval {card.interval_days}d
            </div>
          </button>

          {flipped && (
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 animate-[slideIn_.15s_ease]">
              {ratings.map((r) => (
                <button
                  key={r.value}
                  onClick={() => review(r.value)}
                  className={`btn ${r.color}`}
                >
                  {r.label}
                </button>
              ))}
            </div>
          )}
          <p className="text-center text-[11px] text-slate-400">
            {flipped ? 'Rate your recall to schedule the next review.' : 'Flip the card to reveal the answer and rate it.'}
          </p>
        </div>
      )}

      <div className="grid gap-4 lg:grid-cols-2">
        <Card title="Generate from a document">
          <div className="flex flex-wrap items-end gap-3">
            <div className="flex-1 min-w-[180px]">
              <Field label="Document">
                <Select value={docId} onChange={(e) => setDocId(Number(e.target.value))}>
                  <option value={0}>Choose a ready document...</option>
                  {docs.map((d) => <option key={d.id} value={d.id}>{d.original_name}</option>)}
                </Select>
              </Field>
            </div>
            <div className="w-32">
              <Field label="Count">
                <Select value={count} onChange={(e) => setCount(Number(e.target.value))}>
                  {[5, 10, 15, 20, 30].map((n) => <option key={n} value={n}>{n}</option>)}
                </Select>
              </Field>
            </div>
            <Button onClick={generate} loading={busy} disabled={docs.length === 0}>
              <Plus className="h-4 w-4" /> Generate
            </Button>
          </div>
          {docs.length === 0 && (
            <p className="text-xs text-slate-400 mt-3 flex items-center gap-1">
              <FileText className="h-3.5 w-3.5" />
              <Link to="/documents" className="text-brand-600 dark:text-brand-400 hover:underline">Upload a document</Link> to generate flashcards from it.
            </p>
          )}
        </Card>

        <Card title="From quiz mistakes">
          <p className="text-sm text-slate-500 dark:text-slate-400 mb-3">
            Turn the questions you got wrong into flashcards for focused revision.
          </p>
          <Button variant="secondary" onClick={fromMistakes} loading={busy}>
            <RefreshCw className="h-4 w-4" /> Create from my mistakes
          </Button>
        </Card>
      </div>

      {all.length > 0 && (
        <Card title={`All flashcards (${all.length})`}>
          <div className="grid gap-2 md:grid-cols-2">
            {all.slice(0, 12).map((c) => (
              <div key={c.id} className="flex items-center gap-2 rounded-lg border p-3 group">
                <div className="flex-1 min-w-0">
                  <div className="text-sm font-medium truncate">{c.question}</div>
                  <div className="text-xs text-slate-400 truncate">{c.answer}</div>
                </div>
                <Badge color={diffColor[c.difficulty] || 'slate'}>{c.difficulty}</Badge>
                <button onClick={() => delCard(c)} className="text-slate-300 hover:text-red-500 opacity-0 group-hover:opacity-100 transition" title="Delete">
                  <Trash2 className="h-4 w-4" />
                </button>
              </div>
            ))}
          </div>
        </Card>
      )}
    </div>
  )
}
