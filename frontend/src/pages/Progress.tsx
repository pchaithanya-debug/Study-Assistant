import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { TrendingUp, Clock, Target, BarChart3, ArrowRight, Layers, ClipboardList } from 'lucide-react'
import {
  ResponsiveContainer, LineChart, Line, XAxis, YAxis, Tooltip, CartesianGrid,
  BarChart, Bar, Legend,
} from 'recharts'
import { api, errMsg, fmtMinutes } from '../lib/api'
import { Card, Badge, Progress, SkeletonCards, EmptyState } from '../components/ui/primitives'
import { useToast } from '../components/ui/Toast'

interface SubjectPerf {
  subject: string
  topic_count: number
  quizzes_taken: number
  avg_accuracy: number
  mastery: number
  status: string
}

interface TopicPerf {
  topic: string
  subject: string
  attempts: number
  correct: number
  accuracy: number
  status: string
  last_percentage: number | null
}

interface Analytics {
  overall_progress: number
  streak: number
  xp: number
  level: number
  total_study_minutes: number
  quizzes_taken: number
  avg_quiz_score: number
  perfect_quizzes: number
  flashcards_reviewed: number
  tasks_completed: number
  quiz_scores_over_time: { date: string; score: number }[]
  study_minutes_over_time: { date: string; minutes: number }[]
  subject_performance: SubjectPerf[]
  topic_performance: TopicPerf[]
  accuracy_over_time: { date: string; accuracy: number }[]
  improvement: number
}

const statusColor: Record<string, string> = { strong: 'green', improving: 'amber', weak: 'red', needs_work: 'red', average: 'amber' }

export default function ProgressPage() {
  const { toast } = useToast()
  const [data, setData] = useState<Analytics | null>(null)

  useEffect(() => {
    api.get('/progress').then((r) => setData(r.data)).catch((e) => toast(errMsg(e), 'error'))
  }, [])

  if (!data) return <SkeletonCards count={3} />

  const scoreData = data.quiz_scores_over_time.length
    ? data.quiz_scores_over_time
    : data.accuracy_over_time.map((a) => ({ date: a.date, score: a.accuracy }))
  const studyData = data.study_minutes_over_time

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold">Progress & Analytics</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">Your learning at a glance — all fed by real activity.</p>
        </div>
        <div className="flex items-center gap-2">
          <Badge color={data.improvement >= 0 ? 'green' : 'red'}>
            <TrendingUp className="h-3 w-3" /> {data.improvement >= 0 ? '+' : ''}{data.improvement}% trend
          </Badge>
        </div>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
        <Card><div className="text-xs text-slate-400 mb-1">Overall progress</div><div className="text-2xl font-bold">{Math.round(data.overall_progress)}%</div></Card>
        <Card><div className="text-xs text-slate-400 mb-1">Quiz score</div><div className="text-2xl font-bold">{Math.round(data.avg_quiz_score)}%</div><div className="text-xs text-slate-400">{data.quizzes_taken} taken</div></Card>
        <Card><div className="text-xs text-slate-400 mb-1">Study time</div><div className="text-2xl font-bold">{fmtMinutes(data.total_study_minutes)}</div><div className="text-xs text-slate-400">{data.streak}-day streak</div></Card>
        <Card><div className="text-xs text-slate-400 mb-1">Flashcards</div><div className="text-2xl font-bold">{data.flashcards_reviewed}</div><div className="text-xs text-slate-400">reviewed</div></Card>
        <Card><div className="text-xs text-slate-400 mb-1">Tasks done</div><div className="text-2xl font-bold">{data.tasks_completed}</div><div className="text-xs text-slate-400">{data.perfect_quizzes} perfect quizzes</div></Card>
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <Card title="Quiz scores over time">
          {scoreData.length === 0 ? (
            <EmptyState icon={<ClipboardList className="h-8 w-8" />} title="No quiz data yet" message="Take a quiz to start tracking your scores." />
          ) : (
            <ResponsiveContainer width="100%" height={260}>
              <LineChart data={scoreData}>
                <CartesianGrid strokeDasharray="3 3" className="opacity-20" />
                <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Line type="monotone" dataKey="score" name="Score %" stroke="#6366f1" strokeWidth={2} dot={{ r: 3 }} />
              </LineChart>
            </ResponsiveContainer>
          )}
        </Card>

        <Card title="Study minutes over time">
          {studyData.length === 0 ? (
            <EmptyState icon={<Clock className="h-8 w-8" />} title="No study time yet" message="Use the Study Timer to log sessions." />
          ) : (
            <ResponsiveContainer width="100%" height={260}>
              <BarChart data={studyData}>
                <CartesianGrid strokeDasharray="3 3" className="opacity-20" />
                <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="minutes" name="Minutes" fill="#10b981" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          )}
        </Card>
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <Card title="Subject performance">
          {data.subject_performance.length === 0 ? (
            <EmptyState icon={<BarChart3 className="h-8 w-8" />} title="No subjects yet" message="Add subjects in Settings." />
          ) : (
            <div className="space-y-4">
              {data.subject_performance.map((s) => (
                <div key={s.subject}>
                  <div className="flex items-center justify-between text-sm mb-1">
                    <span className="font-medium">{s.subject}</span>
                    <span className="text-xs text-slate-400">
                      {s.quizzes_taken} quizzes · {Math.round(s.avg_accuracy)}% avg
                    </span>
                  </div>
                  <Progress value={s.mastery} color={s.mastery >= 70 ? 'bg-emerald-500' : s.mastery >= 45 ? 'bg-amber-500' : 'bg-red-500'} />
                  <div className="mt-1 text-[11px] text-slate-400">{s.topic_count} topics · mastery {Math.round(s.mastery)}%</div>
                </div>
              ))}
            </div>
          )}
        </Card>

        <Card title="Topic performance">
          {data.topic_performance.length === 0 ? (
            <EmptyState icon={<Layers className="h-8 w-8" />} title="No topic data yet" message="Quiz performance builds topic analytics." />
          ) : (
            <div className="space-y-2">
              {data.topic_performance.slice(0, 10).map((t, i) => (
                <div key={i} className="flex items-center gap-3 rounded-lg border p-3">
                  <div className="flex-1 min-w-0">
                    <div className="text-sm font-medium truncate">{t.topic}</div>
                    <div className="text-xs text-slate-400">{t.subject} · {t.attempts} attempts</div>
                  </div>
                  <Badge color={statusColor[t.status] || 'slate'}>{t.status.replace('_', ' ')}</Badge>
                  <span className="text-sm font-bold w-12 text-right">{Math.round(t.accuracy)}%</span>
                </div>
              ))}
            </div>
          )}
        </Card>
      </div>

      {data.topic_performance.some((t) => t.status === 'weak' || t.status === 'needs_work') && (
        <Card className="bg-brand-50/60 dark:bg-brand-500/5">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-2 text-sm font-medium">
              <Target className="h-4 w-4 text-brand-600" />
              Keep practicing your weak topics to raise your overall score.
            </div>
            <div className="flex gap-2">
              <Link to="/quizzes" className="btn-secondary !py-1.5"><ClipboardList className="h-4 w-4" /> Adaptive quiz</Link>
              <Link to="/flashcards" className="btn-primary !py-1.5"><Layers className="h-4 w-4" /> Flashcards <ArrowRight className="h-3.5 w-3.5" /></Link>
            </div>
          </div>
        </Card>
      )}
    </div>
  )
}
