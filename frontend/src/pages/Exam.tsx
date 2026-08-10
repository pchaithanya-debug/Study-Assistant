import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { GraduationCap, Clock, ListChecks, Target, ShieldCheck } from 'lucide-react'
import { api, errMsg } from '../lib/api'
import { Button, Card, Field, Select, Badge, EmptyState, SkeletonCards } from '../components/ui/primitives'
import { useToast } from '../components/ui/Toast'

interface Subject { id: number; name: string; topics: { name: string }[] }

export default function Exam() {
  const { toast } = useToast()
  const nav = useNavigate()
  const [subjects, setSubjects] = useState<Subject[] | null>(null)
  const [subjectId, setSubjectId] = useState(0)
  const [topics, setTopics] = useState<string[]>([])
  const [count, setCount] = useState(10)
  const [duration, setDuration] = useState(15)
  const [difficulty, setDifficulty] = useState('Medium')
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    api.get('/users/subjects').then((r) => setSubjects(r.data)).catch((e) => toast(errMsg(e), 'error'))
  }, [])

  const start = async () => {
    if (!subjectId) return toast('Choose a subject for your exam', 'error')
    setBusy(true)
    try {
      const r = await api.post('/quizzes/exam', {
        subject_id: subjectId,
        topics: topics.length ? topics : undefined,
        question_count: count,
        duration_minutes: duration,
        difficulty,
      })
      toast('Exam generated. Good luck!', 'success')
      nav(`/quizzes/${r.data.id}`)
    } catch (e) {
      toast(errMsg(e), 'error')
    } finally {
      setBusy(false)
    }
  }

  if (!subjects) return <SkeletonCards count={2} />

  const selected = subjects.find((s) => s.id === subjectId)

  return (
    <div className="max-w-2xl mx-auto space-y-4">
      <div className="text-center">
        <div className="inline-flex h-14 w-14 items-center justify-center rounded-2xl bg-brand-600 text-white mb-3">
          <GraduationCap className="h-7 w-7" />
        </div>
        <h1 className="text-2xl font-bold">Exam Mode</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
          Timed, full-length exam with instant auto-grading and per-question explanations.
        </p>
      </div>

      {subjects.length === 0 ? (
        <Card>
          <EmptyState
            icon={<GraduationCap className="h-10 w-10" />}
            title="No subjects yet"
            message="Add subjects in Settings, then generate an exam to test your preparation."
          />
        </Card>
      ) : (
        <Card title="Exam settings">
          <div className="space-y-4">
            <Field label="Subject">
              <Select value={subjectId} onChange={(e) => setSubjectId(Number(e.target.value))}>
                <option value={0}>Choose subject...</option>
                {subjects.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}
              </Select>
            </Field>

            {selected && selected.topics.length > 0 && (
              <Field label="Topics (optional — leave all unchecked for the whole subject)">
                <div className="flex flex-wrap gap-2">
                  {selected.topics.map((t, i) => {
                    const active = topics.includes(t.name)
                    return (
                      <button
                        key={i}
                        onClick={() =>
                          setTopics((prev) => (active ? prev.filter((x) => x !== t.name) : [...prev, t.name]))
                        }
                        className={`badge border ${
                          active
                            ? 'bg-brand-600 text-white border-brand-600'
                            : 'bg-white dark:bg-slate-800 border-slate-300 dark:border-slate-700 hover:border-brand-400'
                        }`}
                      >
                        {t.name}
                      </button>
                    )
                  })}
                </div>
              </Field>
            )}

            <div className="grid gap-4 sm:grid-cols-3">
              <Field label="Questions">
                <Select value={count} onChange={(e) => setCount(Number(e.target.value))}>
                  {[5, 10, 15, 20, 25, 30].map((n) => <option key={n} value={n}>{n}</option>)}
                </Select>
              </Field>
              <Field label="Duration (min)">
                <Select value={duration} onChange={(e) => setDuration(Number(e.target.value))}>
                  {[10, 15, 20, 30, 45, 60].map((n) => <option key={n} value={n}>{n} min</option>)}
                </Select>
              </Field>
              <Field label="Difficulty">
                <Select value={difficulty} onChange={(e) => setDifficulty(e.target.value)}>
                  <option>Easy</option>
                  <option>Medium</option>
                  <option>Hard</option>
                </Select>
              </Field>
            </div>

            <div className="flex flex-wrap gap-2 text-xs text-slate-500 dark:text-slate-400">
              <Badge color="slate"><Clock className="h-3 w-3" /> Auto-submit on timeout</Badge>
              <Badge color="slate"><ListChecks className="h-3 w-3" /> Question palette</Badge>
              <Badge color="slate"><Target className="h-3 w-3" /> Adaptive difficulty option</Badge>
              <Badge color="slate"><ShieldCheck className="h-3 w-3" /> Saved as exam attempt</Badge>
            </div>

            <Button onClick={start} loading={busy} className="w-full">
              <GraduationCap className="h-4 w-4" /> Start exam
            </Button>
          </div>
        </Card>
      )}

      <p className="text-xs text-slate-400 text-center">
        Exams are scored instantly and feed your subject mastery & weak-topic analysis.
      </p>
    </div>
  )
}
