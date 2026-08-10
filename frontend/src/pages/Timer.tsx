import { useEffect, useRef, useState } from 'react'
import { Play, Pause, RotateCcw, Timer as TimerIcon, Coffee, BookOpen, Flame, Loader2 } from 'lucide-react'
import { api, errMsg, fmtDate, fmtTime } from '../lib/api'
import { Button, Card, Field, Select, Input, Badge, EmptyState, SkeletonCards } from '../components/ui/primitives'
import { useToast } from '../components/ui/Toast'

interface Subject { id: number; name: string }
interface Session {
  id: number
  subject_id: number | null
  subject_name: string
  topic: string
  mode: string
  duration_minutes: number
  completed: boolean
  created_at: string
}

const presets = [
  { label: 'Pomodoro', minutes: 25, mode: 'pomodoro', icon: TimerIcon },
  { label: 'Short break', minutes: 5, mode: 'break', icon: Coffee },
  { label: 'Focus', minutes: 50, mode: 'focus', icon: BookOpen },
]

export default function Timer() {
  const { toast } = useToast()
  const [subjects, setSubjects] = useState<Subject[]>([])
  const [sessions, setSessions] = useState<Session[] | null>(null)
  const [subjectId, setSubjectId] = useState(0)
  const [topic, setTopic] = useState('')
  const [totalSeconds, setTotalSeconds] = useState(25 * 60)
  const [left, setLeft] = useState(25 * 60)
  const [running, setRunning] = useState(false)
  const [recording, setRecording] = useState(false)
  const [mode, setMode] = useState('pomodoro')
  const intervalRef = useRef<ReturnType<typeof setInterval> | null>(null)

  const loadSessions = () =>
    api.get('/timer/sessions').then((r) => setSessions(r.data)).catch((e) => toast(errMsg(e), 'error'))

  useEffect(() => {
    api.get('/users/subjects').then((r) => setSubjects(r.data)).catch(() => {})
    loadSessions()
  }, [])

  const setPreset = (minutes: number, m: string) => {
    setTotalSeconds(minutes * 60)
    setLeft(minutes * 60)
    setRunning(false)
    setMode(m)
  }

  const record = async (mins: number) => {
    setRecording(true)
    try {
      const payload: Record<string, unknown> = {
        subject_id: subjectId || undefined,
        subject_name: subjectId ? undefined : 'General study',
        topic,
        mode,
        duration_minutes: mins,
      }
      await api.post('/timer/sessions', payload)
      toast(`Session recorded: ${mins} minutes`, 'success')
      await loadSessions()
    } catch (e) {
      toast(errMsg(e), 'error')
    } finally {
      setRecording(false)
    }
  }

  const toggle = () => {
    if (!running && left <= 0) return
    setRunning((r) => !r)
  }

  useEffect(() => {
    if (!running) return
    intervalRef.current = setInterval(() => {
      setLeft((s) => {
        if (s <= 1) {
          if (intervalRef.current) clearInterval(intervalRef.current)
          setRunning(false)
          record(totalSeconds / 60)
          return 0
        }
        return s - 1
      })
    }, 1000)
    return () => { if (intervalRef.current) clearInterval(intervalRef.current) }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [running])

  const reset = () => {
    setRunning(false)
    setLeft(totalSeconds)
  }

  const mm = String(Math.floor(left / 60)).padStart(2, '0')
  const ss = String(left % 60).padStart(2, '0')
  const pct = totalSeconds ? ((totalSeconds - left) / totalSeconds) * 100 : 0

  if (!sessions) return <SkeletonCards count={2} />

  return (
    <div className="space-y-4 max-w-4xl mx-auto">
      <div className="text-center">
        <h1 className="text-2xl font-bold">Study Timer</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">Focus sessions that track your study time and streak.</p>
      </div>

      <div className="grid gap-4 lg:grid-cols-[1fr_300px]">
        <Card className="text-center">
          <div className="flex justify-center gap-2 mb-6">
            {presets.map((p) => {
              const Icon = p.icon
              return (
                <button
                  key={p.label}
                  onClick={() => setPreset(p.minutes, p.mode)}
                  className={`flex flex-col items-center gap-1 rounded-xl border px-4 py-3 text-xs font-medium transition ${
                    mode === p.mode && totalSeconds === p.minutes * 60
                      ? 'border-brand-500 bg-brand-50 text-brand-700 dark:bg-brand-500/10 dark:text-brand-400'
                      : 'hover:border-brand-400/50'
                  }`}
                >
                  <Icon className="h-4 w-4" />
                  {p.label}
                  <span className="text-slate-400">{p.minutes}m</span>
                </button>
              )
            })}
          </div>

          <div className="relative inline-flex items-center justify-center">
            <svg width="260" height="260" className="-rotate-90">
              <circle cx="130" cy="130" r="118" fill="none" strokeWidth="10" className="stroke-slate-200 dark:stroke-slate-800" />
              <circle
                cx="130" cy="130" r="118" fill="none" strokeWidth="10" strokeLinecap="round"
                className="stroke-brand-500 transition-all duration-1000"
                strokeDasharray={2 * Math.PI * 118}
                strokeDashoffset={2 * Math.PI * 118 * (1 - pct / 100)}
              />
            </svg>
            <div className="absolute inset-0 flex flex-col items-center justify-center">
              <div className="text-6xl font-bold tabular-nums">{mm}:{ss}</div>
              <div className="text-xs text-slate-400 mt-2">{running ? 'Focus!' : left === totalSeconds ? 'Ready' : left === 0 ? 'Done!' : 'Paused'}</div>
            </div>
          </div>

          <div className="mt-6 flex items-center justify-center gap-2">
            <Button onClick={toggle} loading={recording} disabled={left <= 0 && !running}>
              {recording ? <Loader2 className="h-4 w-4 animate-spin" /> : running ? <Pause className="h-4 w-4" /> : <Play className="h-4 w-4" />}
              {running ? 'Pause' : left <= 0 ? 'Saving...' : 'Start'}
            </Button>
            <Button variant="secondary" onClick={reset}><RotateCcw className="h-4 w-4" /> Reset</Button>
          </div>
          <p className="text-[11px] text-slate-400 mt-3">
            {left === 0 ? 'Session recorded automatically. ' : ''}Completed sessions are counted in your streak and analytics.
          </p>
        </Card>

        <Card title="Session details">
          <div className="space-y-4">
            <Field label="Subject">
              <Select value={subjectId} onChange={(e) => setSubjectId(Number(e.target.value))}>
                <option value={0}>General study</option>
                {subjects.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}
              </Select>
            </Field>
            <Field label="Topic (optional)">
              <Input value={topic} onChange={(e) => setTopic(e.target.value)} placeholder="e.g. Recursion" />
            </Field>
            <div className="rounded-lg border p-3 text-xs text-slate-500 dark:text-slate-400 flex items-center gap-2">
              <Flame className="h-4 w-4 text-orange-500" />
              Sessions log automatically when the timer completes.
            </div>
          </div>
        </Card>
      </div>

      <Card title="Recent sessions">
        {sessions.length === 0 ? (
          <EmptyState icon={<TimerIcon className="h-10 w-10" />} title="No sessions yet" message="Start a timer and complete it to record your first study session." />
        ) : (
          <div className="grid gap-2 md:grid-cols-2">
            {sessions.slice(0, 8).map((s) => (
              <div key={s.id} className="flex items-center gap-3 rounded-lg border p-3">
                <Badge color={s.completed ? 'green' : 'slate'}>{s.mode}</Badge>
                <div className="flex-1 min-w-0">
                  <div className="text-sm font-medium truncate">{s.subject_name}</div>
                  {s.topic && <div className="text-xs text-slate-400 truncate">{s.topic}</div>}
                </div>
                <span className="text-xs font-medium">{s.duration_minutes}m</span>
                <span className="text-[11px] text-slate-400 shrink-0">{fmtDate(s.created_at)} {fmtTime(s.created_at)}</span>
              </div>
            ))}
          </div>
        )}
      </Card>
    </div>
  )
}
