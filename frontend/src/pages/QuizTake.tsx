import { useEffect, useMemo, useRef, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { ArrowLeft, ArrowRight, CheckCircle2, XCircle, Timer, Flag, Send } from 'lucide-react'
import { api, errMsg, fmtDate } from '../lib/api'
import { Button, Card, Badge, Skeleton, Progress } from '../components/ui/primitives'
import { useToast } from '../components/ui/Toast'

interface Question {
  id: number
  text: string
  question_type: string
  difficulty: string
  options: string[]
  topic: string
  marks: number
  explanation: string | null
}

interface Quiz {
  id: number
  title: string
  difficulty: string
  question_type: string
  duration_minutes: number
  source: string
  created_at: string
  questions: Question[]
}

interface ResultItem {
  question_id: number
  question: string
  user_answer: string
  correct_answer: string
  is_correct: boolean
  topic: string
  explanation: string
}

interface Result {
  score: number
  correct: number
  incorrect: number
  total: number
  percentage: number
  time_taken_seconds: number
  results: ResultItem[]
}

const STORAGE = (id: string) => `sc_quiz_${id}`

export default function QuizTake() {
  const { id } = useParams()
  const { toast } = useToast()
  const [quiz, setQuiz] = useState<Quiz | null>(null)
  const [answers, setAnswers] = useState<Record<number, string>>(() => {
    try {
      return JSON.parse(sessionStorage.getItem(STORAGE(id || '')) || '{}')
    } catch {
      return {}
    }
  })
  const [idx, setIdx] = useState(0)
  const [secondsLeft, setSecondsLeft] = useState<number>(0)
  const [result, setResult] = useState<Result | null>(null)
  const [busy, setBusy] = useState(false)
  const timerRef = useRef<ReturnType<typeof setInterval> | null>(null)

  useEffect(() => {
    api
      .get(`/quizzes/${id}`)
      .then((r) => {
        setQuiz(r.data)
        setSecondsLeft(r.data.duration_minutes * 60)
      })
      .catch((e) => toast(errMsg(e), 'error'))
  }, [id])

  useEffect(() => {
    if (id) sessionStorage.setItem(STORAGE(id), JSON.stringify(answers))
  }, [answers, id])

  const submit = async (auto = false) => {
    if (!quiz || busy || result) return
    setBusy(true)
    try {
      const r = await api.post(`/quizzes/${quiz.id}/submit`, {
        answers: Object.entries(answers)
          .filter(([, v]) => v !== '')
          .map(([question_id, answer]) => ({ question_id: Number(question_id), answer })),
        time_taken_seconds: quiz.duration_minutes * 60 - secondsLeft,
      })
      setResult(r.data)
      if (id) sessionStorage.removeItem(STORAGE(id))
      if (auto) toast('Time is up — quiz auto-submitted.', 'info')
    } catch (e) {
      toast(errMsg(e), 'error')
    } finally {
      setBusy(false)
    }
  }

  useEffect(() => {
    if (!quiz || result) return
    timerRef.current = setInterval(() => {
      setSecondsLeft((s) => {
        if (s <= 1) {
          if (timerRef.current) clearInterval(timerRef.current)
          submit(true)
          return 0
        }
        return s - 1
      })
    }, 1000)
    return () => { if (timerRef.current) clearInterval(timerRef.current) }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [quiz, result])

  const q = quiz?.questions[idx]
  const answeredCount = useMemo(() => Object.values(answers).filter((a) => a !== '').length, [answers])

  if (!quiz) {
    return (
      <div className="space-y-4 max-w-3xl mx-auto">
        <Skeleton className="h-8 w-72" />
        <Skeleton className="h-96" />
      </div>
    )
  }

  // ---------- Results ----------
  if (result) {
    const pass = result.percentage >= 75
    return (
      <div className="max-w-3xl mx-auto space-y-4">
        <Card className="text-center">
          <div
            className={`mx-auto flex h-20 w-20 items-center justify-center rounded-full mb-4 ${
              pass
                ? 'bg-emerald-100 text-emerald-600 dark:bg-emerald-500/15 dark:text-emerald-400'
                : 'bg-amber-100 text-amber-600 dark:bg-amber-500/15 dark:text-amber-400'
            }`}
          >
            {pass ? <CheckCircle2 className="h-10 w-10" /> : <XCircle className="h-10 w-10" />}
          </div>
          <h1 className="text-3xl font-bold">{Math.round(result.percentage)}%</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
            {result.correct} / {result.total} correct · {Math.floor(result.time_taken_seconds / 60)}m {result.time_taken_seconds % 60}s
          </p>
          <div className="mt-5 flex justify-center gap-2 flex-wrap">
            <Link to="/quizzes" className="btn-secondary">All quizzes</Link>
            <Link to="/progress" className="btn-primary">View analytics</Link>
          </div>
        </Card>

        {result.results.map((r, i) => (
          <Card key={i} className={`!p-4 ${r.is_correct ? 'border-emerald-200 dark:border-emerald-500/25' : 'border-red-200 dark:border-red-500/25'}`}>
            <div className="flex items-start gap-3">
              {r.is_correct
                ? <CheckCircle2 className="h-5 w-5 text-emerald-500 shrink-0 mt-0.5" />
                : <XCircle className="h-5 w-5 text-red-500 shrink-0 mt-0.5" />}
              <div className="flex-1 min-w-0">
                <div className="text-sm font-medium">{i + 1}. {r.question}</div>
                {!r.is_correct && (
                  <div className="mt-1 text-sm">
                    <span className="text-slate-400">Your answer: </span>
                    <span className="text-red-500">{r.user_answer || '(blank)'}</span>
                  </div>
                )}
                <div className="mt-0.5 text-sm">
                  <span className="text-slate-400">Correct: </span>
                  <span className="text-emerald-600 dark:text-emerald-400 font-medium">{r.correct_answer}</span>
                </div>
                {r.explanation && (
                  <p className="mt-2 text-xs text-slate-500 dark:text-slate-400 bg-slate-50 dark:bg-slate-800/50 rounded-lg p-2.5">
                    {r.explanation}
                  </p>
                )}
                {r.topic && <Badge color="violet" className="mt-2">{r.topic}</Badge>}
              </div>
            </div>
          </Card>
        ))}
      </div>
    )
  }

  // ---------- Taking the quiz ----------
  const mm = String(Math.floor(secondsLeft / 60)).padStart(2, '0')
  const ss = String(secondsLeft % 60).padStart(2, '0')

  return (
    <div className="max-w-3xl mx-auto space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold">{quiz.title}</h1>
          <p className="text-xs text-slate-400 mt-0.5">
            {quiz.questions.length} questions · {quiz.difficulty} · {fmtDate(quiz.created_at)}
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Badge color={secondsLeft < 60 ? 'red' : 'slate'}>
            <Timer className="h-3 w-3" /> {mm}:{ss}
          </Badge>
          <Badge color="blue">{answeredCount}/{quiz.questions.length}</Badge>
        </div>
      </div>

      <Progress value={(answeredCount / quiz.questions.length) * 100} className="h-1.5" />

      {q && (
        <Card className="!p-6">
          <div className="flex items-center justify-between mb-4">
            <Badge color="slate">Question {idx + 1} of {quiz.questions.length}</Badge>
            {q.topic && <Badge color="violet">{q.topic}</Badge>}
          </div>
          <h2 className="text-base font-semibold mb-4">{q.text}</h2>

          {q.options.length > 0 ? (
            <div className="space-y-2">
              {q.options.map((opt, oi) => {
                const selected = answers[q.id] === opt
                return (
                  <button
                    key={oi}
                    onClick={() => setAnswers((a) => ({ ...a, [q.id]: opt }))}
                    className={`w-full flex items-start gap-3 rounded-lg border px-4 py-3 text-left text-sm transition ${
                      selected
                        ? 'border-brand-500 bg-brand-50 dark:bg-brand-500/10 ring-1 ring-brand-500'
                        : 'hover:border-brand-400/50 hover:bg-slate-50 dark:hover:bg-slate-800/50'
                    }`}
                  >
                    <span className={`flex h-6 w-6 shrink-0 items-center justify-center rounded-full text-xs font-bold mt-0.5 ${
                      selected ? 'bg-brand-600 text-white' : 'bg-slate-100 dark:bg-slate-800 text-slate-500'
                    }`}>
                      {String.fromCharCode(65 + oi)}
                    </span>
                    {opt}
                  </button>
                )
              })}
            </div>
          ) : (
            <textarea
              value={answers[q.id] || ''}
              onChange={(e) => setAnswers((a) => ({ ...a, [q.id]: e.target.value }))}
              placeholder="Type your answer..."
              rows={4}
              className="input"
            />
          )}
        </Card>
      )}

      <div className="flex flex-wrap items-center justify-between gap-3">
        <Button variant="ghost" onClick={() => setIdx((i) => Math.max(0, i - 1))} disabled={idx === 0}>
          <ArrowLeft className="h-4 w-4" /> Previous
        </Button>

        <div className="flex flex-wrap gap-1.5 order-last sm:order-none w-full sm:w-auto justify-center">
          {quiz.questions.map((qq, i) => (
            <button
              key={qq.id}
              onClick={() => setIdx(i)}
              className={`h-8 w-8 rounded-lg text-xs font-medium border transition ${
                i === idx
                  ? 'border-brand-500 bg-brand-600 text-white'
                  : (answers[qq.id] || '') !== ''
                    ? 'bg-emerald-50 border-emerald-300 text-emerald-700 dark:bg-emerald-500/10 dark:text-emerald-400'
                    : 'hover:border-brand-400/50'
              }`}
            >
              {i + 1}
            </button>
          ))}
        </div>

        {idx < quiz.questions.length - 1 ? (
          <Button onClick={() => setIdx((i) => Math.min(quiz.questions.length - 1, i + 1))}>
            Next <ArrowRight className="h-4 w-4" />
          </Button>
        ) : (
          <Button variant="danger" onClick={() => submit()} loading={busy}>
            <Flag className="h-4 w-4" /> Submit
          </Button>
        )}
      </div>

      <p className="text-xs text-slate-400 flex items-center justify-center gap-1">
        <Send className="h-3 w-3" /> Answers auto-save — you won't lose progress on refresh.
      </p>
    </div>
  )
}
