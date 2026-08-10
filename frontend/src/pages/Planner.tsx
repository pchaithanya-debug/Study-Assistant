import { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { CalendarCheck2, Plus, CheckCircle2, Circle, Loader2, ArrowRight } from 'lucide-react'
import { api, errMsg, fmtDate } from '../lib/api'
import { Button, Card, Badge, Field, Select, EmptyState, SkeletonCards } from '../components/ui/primitives'
import { useToast } from '../components/ui/Toast'

interface Task {
  id: number
  title: string
  subject_name: string
  topic: string
  date: string
  start_time: string
  duration_minutes: number
  priority: number
  status: string
  task_type: string
}

interface Plan {
  id: number
  title: string
  start_date: string
  end_date: string
  status: string
  created_at: string
  tasks: Task[]
}

const todayStr = () => new Date().toISOString().slice(0, 10)

const typeIcon: Record<string, string> = {
  study: '📖', review: '🔁', quiz: '📝', flashcard: '🃏', document: '📄', practice: '✏️', break: '☕',
}

export default function Planner() {
  const { toast } = useToast()
  const [plans, setPlans] = useState<Plan[] | null>(null)
  const [days, setDays] = useState(7)
  const [dailyMinutes, setDailyMinutes] = useState(120)
  const [busy, setBusy] = useState(false)
  const [updating, setUpdating] = useState<number | null>(null)

  const load = () =>
    api.get('/planner').then((r) => setPlans(r.data)).catch((e) => toast(errMsg(e), 'error'))

  useEffect(() => { load() }, [])

  const generate = async () => {
    setBusy(true)
    try {
      await api.post('/planner/generate', { days, daily_minutes: dailyMinutes })
      toast('Personalized study plan generated!', 'success')
      await load()
    } catch (e) {
      toast(errMsg(e), 'error')
    } finally {
      setBusy(false)
    }
  }

  const setStatus = async (task: Task, status: string) => {
    setUpdating(task.id)
    try {
      await api.patch(`/planner/tasks/${task.id}`, { status })
      await load()
    } catch (e) {
      toast(errMsg(e), 'error')
    } finally {
      setUpdating(null)
    }
  }

  const grouped = useMemo(() => {
    if (!plans) return []
    const map = new Map<string, Plan[]>()
    for (const p of plans) {
      const key = p.start_date
      if (!map.has(key)) map.set(key, [])
      map.get(key)!.push(p)
    }
    return Array.from(map.entries()).sort((a, b) => a[0].localeCompare(b[0]))
  }, [plans])

  const allTasks = useMemo(() => (plans || []).flatMap((p) => p.tasks), [plans])
  const completed = allTasks.filter((t) => t.status === 'completed').length
  const progress = allTasks.length ? Math.round((completed / allTasks.length) * 100) : 0

  if (!plans) return <SkeletonCards count={3} />

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold">Study Planner</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
            Built from your subjects, weak topics, exam date and available time.
          </p>
        </div>
      </div>

      <Card title="Generate a new plan">
        <div className="flex flex-wrap items-end gap-3">
          <div className="w-32">
            <Field label="Days">
              <Select value={days} onChange={(e) => setDays(Number(e.target.value))}>
                {[3, 5, 7, 14, 21, 30].map((n) => <option key={n} value={n}>{n} days</option>)}
              </Select>
            </Field>
          </div>
          <div className="w-44">
            <Field label="Minutes per day">
              <Select value={dailyMinutes} onChange={(e) => setDailyMinutes(Number(e.target.value))}>
                {[30, 60, 90, 120, 180, 240].map((n) => <option key={n} value={n}>{n} min</option>)}
              </Select>
            </Field>
          </div>
          <Button onClick={generate} loading={busy}>
            <Plus className="h-4 w-4" /> Generate plan
          </Button>
          <p className="text-xs text-slate-400 w-full lg:w-auto lg:flex-1">
            Uses your top priority subjects and weakest topics first.
          </p>
        </div>
      </Card>

      {allTasks.length > 0 && (
        <Card>
          <div className="flex items-center gap-4">
            <div className="text-3xl font-bold">{progress}%</div>
            <div className="flex-1">
              <div className="h-2.5 w-full rounded-full bg-slate-200 dark:bg-slate-800 overflow-hidden">
                <div className="h-full bg-emerald-500 transition-all" style={{ width: `${progress}%` }} />
              </div>
              <div className="text-xs text-slate-400 mt-1.5">{completed} of {allTasks.length} tasks completed across {plans.length} plan{plans.length > 1 ? 's' : ''}</div>
            </div>
          </div>
        </Card>
      )}

      {plans.length === 0 ? (
        <Card>
          <EmptyState
            icon={<CalendarCheck2 className="h-10 w-10" />}
            title="No study plan yet"
            message="Generate a plan to get a personalized day-by-day schedule."
          />
        </Card>
      ) : (
        grouped.map(([date, datePlans]) => {
          const isToday = date === todayStr()
          return (
            <div key={date} className="space-y-3">
              <div className="flex items-center gap-2">
                <h2 className="text-sm font-semibold text-slate-600 dark:text-slate-300">
                  {fmtDate(date)} <span className="font-normal text-slate-400">· {date}</span>
                </h2>
                {isToday && <Badge color="brand" className="bg-brand-600 text-white">Today</Badge>}
              </div>
              {datePlans.map((p) => (
                <Card key={p.id} className="!p-4">
                  <div className="flex items-center justify-between mb-3">
                    <div className="text-sm font-semibold">{p.title}</div>
                    <Badge color="slate">{p.tasks.length} tasks</Badge>
                  </div>
                  <div className="space-y-2">
                    {p.tasks.map((t) => (
                      <div key={t.id} className={`flex items-center gap-3 rounded-lg border p-3 ${t.status === 'completed' ? 'opacity-60' : ''}`}>
                        <button
                          onClick={() => setStatus(t, t.status === 'completed' ? 'pending' : 'completed')}
                          className="shrink-0 text-slate-300 hover:text-emerald-500 transition"
                          title={t.status === 'completed' ? 'Mark as pending' : 'Mark complete'}
                        >
                          {updating === t.id ? (
                            <Loader2 className="h-5 w-5 animate-spin text-brand-500" />
                          ) : t.status === 'completed' ? (
                            <CheckCircle2 className="h-5 w-5 text-emerald-500" />
                          ) : (
                            <Circle className="h-5 w-5" />
                          )}
                        </button>
                        <span className="text-lg shrink-0">{typeIcon[t.task_type] || '📌'}</span>
                        <div className="flex-1 min-w-0">
                          <div className={`text-sm font-medium truncate ${t.status === 'completed' ? 'line-through text-slate-400' : ''}`}>
                            {t.title}
                          </div>
                          <div className="text-xs text-slate-400 flex items-center gap-2 flex-wrap">
                            <span>{t.subject_name || t.topic || 'General'}</span>
                            {t.topic && <Badge color="violet">{t.topic}</Badge>}
                          </div>
                        </div>
                        <div className="text-right shrink-0">
                          <div className="text-xs font-medium">{t.start_time}</div>
                          <div className="text-[11px] text-slate-400">{t.duration_minutes} min · {t.priority === 1 ? 'high' : t.priority === 2 ? 'med' : 'low'}</div>
                        </div>
                      </div>
                    ))}
                  </div>
                </Card>
              ))}
            </div>
          )
        })
      )}

      <div className="flex flex-wrap gap-2 text-xs text-slate-400 items-center">
        <span className="inline-flex items-center gap-1"><CheckCircle2 className="h-3.5 w-3.5 text-emerald-500" /> Click a circle to complete</span>
        <span className="inline-flex items-center gap-1"><ArrowRight className="h-3.5 w-3.5" /> Completed tasks feed your analytics & XP.</span>
        <Link to="/progress" className="text-brand-600 dark:text-brand-400 hover:underline inline-flex items-center gap-1">View progress <ArrowRight className="h-3 w-3" /></Link>
      </div>
    </div>
  )
}
