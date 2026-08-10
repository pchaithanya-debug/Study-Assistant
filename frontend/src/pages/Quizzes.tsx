import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { ClipboardList, Plus, FileText, Sparkles, GraduationCap } from 'lucide-react'
import { api, errMsg, fmtDate } from '../lib/api'
import { Button, Card, Field, Select, Badge, EmptyState, SkeletonCards } from '../components/ui/primitives'
import { useToast } from '../components/ui/Toast'

interface Quiz {
  id: number
  title: string
  difficulty: string
  source: string
  question_count: number
  best_score: number | null
  attempts: number
  created_at: string
}

interface Subject { id: number; name: string }
interface Doc { id: number; original_name: string; status: string }

const sources = [
  { value: 'subject', label: 'From subject' },
  { value: 'topic', label: 'From topic' },
  { value: 'document', label: 'From document' },
  { value: 'adaptive', label: 'Adaptive · my weak topics' },
  { value: 'exam', label: 'Exam style' },
]

const difficultyColor: Record<string, string> = { Easy: 'green', Medium: 'amber', Hard: 'red' }

export default function Quizzes() {
  const { toast } = useToast()
  const nav = useNavigate()
  const [quizzes, setQuizzes] = useState<Quiz[] | null>(null)
  const [subjects, setSubjects] = useState<Subject[]>([])
  const [docs, setDocs] = useState<Doc[]>([])
  const [source, setSource] = useState('subject')
  const [subjectId, setSubjectId] = useState(0)
  const [docId, setDocId] = useState(0)
  const [count, setCount] = useState(5)
  const [difficulty, setDifficulty] = useState('Medium')
  const [qtype, setQtype] = useState('MCQ')
  const [busy, setBusy] = useState(false)

  const load = () =>
    api.get('/quizzes').then((r) => setQuizzes(r.data)).catch((e) => toast(errMsg(e), 'error'))

  const loadRefs = () => {
    api.get('/users/subjects').then((r) => setSubjects(r.data)).catch(() => {})
    api.get('/documents').then((r) => setDocs(r.data.filter((d: Doc) => d.status === 'ready'))).catch(() => {})
  }

  useEffect(() => { load(); loadRefs() }, [])

  const generate = async () => {
    if (source === 'subject' && !subjectId) {
      toast(subjects.length ? 'Choose a subject' : 'Add subjects in Settings first', 'error')
      return
    }
    if (source === 'document' && !docId) {
      toast(docs.length ? 'Choose a document' : 'Upload a document first', 'error')
      return
    }
    setBusy(true)
    try {
      const payload: Record<string, unknown> = {
        source,
        question_count: count,
        difficulty,
        question_type: qtype,
        duration_minutes: Math.max(5, Math.ceil(count * 2)),
      }
      if (source === 'subject') payload.subject_id = subjectId
      if (source === 'document') payload.document_id = docId
      const r = await api.post('/quizzes/generate', payload)
      toast('Quiz generated!', 'success')
      nav(`/quizzes/${r.data.id}`)
    } catch (e) {
      toast(errMsg(e), 'error')
    } finally {
      setBusy(false)
    }
  }

  if (!quizzes) return <SkeletonCards count={3} />

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold">Quizzes</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
            Generated from your material. Results feed your weak-topic analysis.
          </p>
        </div>
        <Link to="/exam" className="btn-secondary">
          <GraduationCap className="h-4 w-4" /> Exam mode
        </Link>
      </div>

      <Card title="Generate a quiz">
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          <Field label="Source">
            <Select value={source} onChange={(e) => setSource(e.target.value)}>
              {sources.map((s) => <option key={s.value} value={s.value}>{s.label}</option>)}
            </Select>
          </Field>

          {source === 'subject' && (
            <Field label="Subject">
              <Select value={subjectId} onChange={(e) => setSubjectId(Number(e.target.value))}>
                <option value={0}>Choose subject...</option>
                {subjects.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}
              </Select>
            </Field>
          )}

          {source === 'document' && (
            <Field label="Document">
              <Select value={docId} onChange={(e) => setDocId(Number(e.target.value))}>
                <option value={0}>Choose document...</option>
                {docs.map((d) => <option key={d.id} value={d.id}>{d.original_name}</option>)}
              </Select>
            </Field>
          )}

          <Field label="Question count">
            <Select value={count} onChange={(e) => setCount(Number(e.target.value))}>
              {[3, 5, 8, 10, 15, 20].map((n) => <option key={n} value={n}>{n} questions</option>)}
            </Select>
          </Field>

          <Field label="Difficulty">
            <Select value={difficulty} onChange={(e) => setDifficulty(e.target.value)}>
              <option>Easy</option>
              <option>Medium</option>
              <option>Hard</option>
            </Select>
          </Field>

          <Field label="Question type">
            <Select value={qtype} onChange={(e) => setQtype(e.target.value)}>
              <option>MCQ</option>
              <option>True/False</option>
              <option>Fill in the blank</option>
              <option>Short answer</option>
              <option>Mixed</option>
            </Select>
          </Field>

          <div className="flex items-end">
            <Button onClick={generate} loading={busy} className="w-full">
              <Plus className="h-4 w-4" /> Generate quiz
            </Button>
          </div>
        </div>
        <p className="text-xs text-slate-400 mt-3 flex items-center gap-1">
          <Sparkles className="h-3.5 w-3.5" /> Adaptive quizzes pull from your weakest topics automatically.
        </p>
      </Card>

      {quizzes.length === 0 ? (
        <Card>
          <EmptyState
            icon={<ClipboardList className="h-10 w-10" />}
            title="No quizzes yet"
            message="Generate your first quiz above — from a subject, a document, or your weak topics."
          />
        </Card>
      ) : (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {quizzes.map((quiz) => (
            <Link key={quiz.id} to={`/quizzes/${quiz.id}`} className="card hover:shadow-pop transition !p-4 block">
              <div className="flex items-start gap-3">
                <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-brand-50 text-brand-600 dark:bg-brand-500/10 dark:text-brand-400">
                  <ClipboardList className="h-5 w-5" />
                </div>
                <div className="flex-1 min-w-0">
                  <div className="text-sm font-medium truncate">{quiz.title}</div>
                  <div className="text-xs text-slate-400 mt-0.5">{fmtDate(quiz.created_at)}</div>
                </div>
              </div>
              <div className="mt-3 flex flex-wrap gap-1.5">
                <Badge color={difficultyColor[quiz.difficulty] || 'slate'}>{quiz.difficulty}</Badge>
                <Badge color="blue">{quiz.question_count} Qs</Badge>
                <Badge color="slate">{quiz.source}</Badge>
              </div>
              <div className="mt-3 text-xs text-slate-400">
                {quiz.attempts > 0
                  ? `Best: ${quiz.best_score}% · ${quiz.attempts} attempt${quiz.attempts > 1 ? 's' : ''}`
                  : 'Not attempted yet'}
              </div>
            </Link>
          ))}
        </div>
      )}

      {docs.length === 0 && (
        <p className="text-xs text-slate-400 flex items-center gap-1">
          <FileText className="h-3.5 w-3.5" />
          <Link to="/documents" className="text-brand-600 dark:text-brand-400 hover:underline">Upload documents</Link> to generate quizzes from your own notes.
        </p>
      )}
    </div>
  )
}
