import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  Flame, Trophy, Target, Layers, ArrowRight, Sparkles, Clock, TrendingUp, BookOpenCheck,
} from 'lucide-react'
import { RadialBarChart, RadialBar, PolarGrid, PolarAngleAxis, Radar, RadarChart, ResponsiveContainer, PolarRadiusAxis } from 'recharts'
import { api, fmtTime, fmtDate, fmtMinutes, errMsg } from '../lib/api'
import { Card, Badge, Progress, SkeletonCards, EmptyState } from '../components/ui/primitives'
import { useToast } from '../components/ui/Toast'

interface DashboardData {
  greeting: string
  overall_progress: number
  streak: number
  xp: number
  level: number
  xp_to_next_level: number
  total_study_minutes: number
  week_study_minutes: number
  quizzes_taken: number
  avg_quiz_score: number | null
  strongest_subject: string | null
  weakest_topic: string | null
  today_minutes_planned: number
  today_tasks: { id: number; title: string; subject: string; status: string; priority: number; task_type: string; duration_minutes: number }[]
  recent_activity: { type: string; title: string; detail: string; time: string; link: string }[]
  recommendations: { title: string; message: string; category: string; priority: number; link: string }[]
  achievements: { code: string; title: string; icon: string }[]
  challenge: { id: number; subject: string; topic: string; question_count: number; duration_minutes: number; xp_reward: number; status: string } | null
  due_flashcards: number
  subject_mastery: { subject: string; mastery: number }[]
  recent_quiz_score: number | null
}

const categoryColor: Record<string, string> = {
  weak_topic: 'red', quiz: 'blue', flashcard: 'amber', task: 'violet', exam: 'red', streak: 'green', general: 'slate',
}

export default function Dashboard() {
  const [data, setData] = useState<DashboardData | null>(null)
  const { toast } = useToast()

  useEffect(() => {
    api
      .get('/dashboard')
      .then((r) => setData(r.data))
      .catch((e) => toast(errMsg(e), 'error'))
  }, [])

  if (!data) return <SkeletonCards count={3} />

  const masteryRadar = data.subject_mastery.map((s) => ({ subject: s.subject, mastery: s.mastery }))

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold">{data.greeting}</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">Here's what matters today.</p>
        </div>
        <Link to="/quizzes" className="btn-primary">
          <Sparkles className="h-4 w-4" /> Take a quiz
        </Link>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Card>
          <div className="flex items-center justify-between mb-2">
            <span className="text-sm text-slate-500">Overall progress</span>
            <TrendingUp className="h-4 w-4 text-brand-500" />
          </div>
          <div className="text-3xl font-bold">{data.overall_progress}%</div>
          <Progress value={data.overall_progress} className="mt-3" />
        </Card>
        <Card>
          <div className="flex items-center justify-between mb-2">
            <span className="text-sm text-slate-500">Study streak</span>
            <Flame className="h-4 w-4 text-orange-500" />
          </div>
          <div className="text-3xl font-bold">{data.streak} <span className="text-base font-medium text-slate-400">days</span></div>
          <div className="text-xs text-slate-400 mt-3">{data.week_study_minutes} min this week</div>
        </Card>
        <Card>
          <div className="flex items-center justify-between mb-2">
            <span className="text-sm text-slate-500">Level {data.level} · XP</span>
            <Trophy className="h-4 w-4 text-amber-500" />
          </div>
          <div className="text-3xl font-bold">{data.xp} <span className="text-base font-medium text-slate-400">XP</span></div>
          <div className="text-xs text-slate-400 mt-3">{data.xp_to_next_level} XP to next level</div>
        </Card>
        <Card>
          <div className="flex items-center justify-between mb-2">
            <span className="text-sm text-slate-500">Average quiz score</span>
            <Target className="h-4 w-4 text-emerald-500" />
          </div>
          <div className="text-3xl font-bold">
            {data.avg_quiz_score != null ? `${data.avg_quiz_score}%` : '—'}
          </div>
          <div className="text-xs text-slate-400 mt-3">{data.quizzes_taken} quizzes taken</div>
        </Card>
      </div>

      <div className="grid gap-4 lg:grid-cols-3">
        {/* Insights */}
        <Card title="Your insights" className="lg:col-span-2">
          <div className="grid gap-4 sm:grid-cols-2">
            <div className="rounded-lg border p-4">
              <div className="text-xs text-slate-400 uppercase tracking-wide mb-1">Strongest subject</div>
              <div className="font-semibold text-emerald-600 dark:text-emerald-400">
                {data.strongest_subject || 'No data yet'}
              </div>
            </div>
            <div className="rounded-lg border p-4">
              <div className="text-xs text-slate-400 uppercase tracking-wide mb-1">Weakest topic</div>
              <div className="font-semibold text-red-600 dark:text-red-400">
                {data.weakest_topic || 'No quiz data yet'}
              </div>
            </div>
            <div className="rounded-lg border p-4">
              <div className="text-xs text-slate-400 uppercase tracking-wide mb-1">Study time</div>
              <div className="font-semibold">{fmtMinutes(data.total_study_minutes)} total</div>
            </div>
            <div className="rounded-lg border p-4">
              <div className="text-xs text-slate-400 uppercase tracking-wide mb-1">Due flashcards</div>
              <div className="font-semibold">{data.due_flashcards} due today</div>
            </div>
          </div>

          <div className="mt-4">
            <h4 className="text-xs font-semibold uppercase tracking-wide text-slate-400 mb-2">Recommended next</h4>
            {data.recommendations.length === 0 ? (
              <EmptyState title="No recommendations yet" message="Take a quiz or upload notes to get personalized advice." />
            ) : (
              <div className="space-y-2">
                {data.recommendations.slice(0, 4).map((r, i) => (
                  <div key={i} className="flex items-start gap-3 rounded-lg border p-3">
                    <Sparkles className="h-4 w-4 text-brand-500 mt-0.5 shrink-0" />
                    <div className="flex-1 min-w-0">
                      <div className="text-sm font-medium">{r.title}</div>
                      <div className="text-xs text-slate-400">{r.message}</div>
                    </div>
                    <Badge color={categoryColor[r.category] || 'slate'}>{r.category.replace('_', ' ')}</Badge>
                  </div>
                ))}
              </div>
            )}
          </div>
        </Card>

        {/* Subject mastery */}
        <Card title="Subject mastery">
          {masteryRadar.length === 0 ? (
            <EmptyState title="No subjects yet" message="Add subjects in Settings to start." />
          ) : (
            <ResponsiveContainer width="100%" height={220}>
              <RadarChart data={masteryRadar} outerRadius="80%">
                <PolarGrid stroke="currentColor" className="opacity-20" />
                <PolarAngleAxis dataKey="subject" tick={{ fontSize: 11, fill: 'currentColor' }} className="opacity-60" />
                <PolarRadiusAxis domain={[0, 100]} tick={false} axisLine={false} />
                <Radar dataKey="mastery" stroke="#6366f1" fill="#6366f1" fillOpacity={0.25} />
              </RadarChart>
            </ResponsiveContainer>
          )}
        </Card>
      </div>

      <div className="grid gap-4 lg:grid-cols-3">
        {/* Today's plan */}
        <Card
          title="Today's plan"
          action={
            <Link to="/planner" className="text-xs text-brand-600 flex items-center gap-1">
              Planner <ArrowRight className="h-3 w-3" />
            </Link>
          }
        >
          {data.today_tasks.length === 0 ? (
            <EmptyState title="Nothing planned today" message="Generate a study plan to see tasks here." action={<Link to="/planner" className="btn-secondary !py-1.5">Go to planner</Link>} />
          ) : (
            <div className="space-y-2">
              {data.today_tasks.map((t) => (
                <div key={t.id} className="flex items-center gap-3 rounded-lg border p-3">
                  <Clock className="h-4 w-4 text-brand-500 shrink-0" />
                  <div className="flex-1 min-w-0">
                    <div className="text-sm font-medium truncate">{t.title}</div>
                    <div className="text-xs text-slate-400">{t.subject} · {t.duration_minutes} min</div>
                  </div>
                  <Badge color={t.status === 'completed' ? 'green' : 'blue'}>{t.status}</Badge>
                </div>
              ))}
            </div>
          )}
        </Card>

        {/* Daily challenge */}
        <Card title="Daily challenge">
          {!data.challenge ? (
            <EmptyState title="No challenge today" message="Complete onboarding actions to generate one." />
          ) : (
            <div className="rounded-lg border border-brand-200 dark:border-brand-500/30 bg-brand-50/60 dark:bg-brand-500/5 p-4 text-center">
              <div className="text-xs font-semibold uppercase tracking-wide text-brand-600 mb-2">{data.challenge.subject}</div>
              <div className="font-bold text-lg mb-1">{data.challenge.topic}</div>
              <div className="text-xs text-slate-400 mb-3">
                {data.challenge.question_count} questions · {data.challenge.duration_minutes} min · +{data.challenge.xp_reward} XP
              </div>
              {data.challenge.status === 'completed' ? (
                <Badge color="green">Completed</Badge>
              ) : (
                <Link to="/quizzes" className="btn-primary w-full !py-1.5">Start challenge</Link>
              )}
            </div>
          )}
        </Card>

        {/* Achievements */}
        <Card
          title="Achievements"
          action={
            <Link to="/achievements" className="text-xs text-brand-600 flex items-center gap-1">
              All <ArrowRight className="h-3 w-3" />
            </Link>
          }
        >
          {data.achievements.length === 0 ? (
            <EmptyState title="No achievements yet" message="Study, quiz and review to unlock your first badge." />
          ) : (
            <div className="grid grid-cols-2 gap-2">
              {data.achievements.map((a) => (
                <div key={a.code} className="flex items-center gap-2 rounded-lg border p-2.5">
                  <Trophy className="h-4 w-4 text-amber-500 shrink-0" />
                  <span className="text-xs font-medium leading-tight">{a.title}</span>
                </div>
              ))}
            </div>
          )}
        </Card>
      </div>

      {/* Recent activity */}
      <Card title="Recent activity">
        {data.recent_activity.length === 0 ? (
          <EmptyState title="No activity yet" message="Your study actions will show up here." />
        ) : (
          <div className="space-y-2">
            {data.recent_activity.map((a, i) => (
              <div key={i} className="flex items-center gap-3 rounded-lg border p-3">
                <BookOpenCheck className="h-4 w-4 text-slate-400 shrink-0" />
                <div className="flex-1 min-w-0">
                  <div className="text-sm font-medium truncate">{a.title}</div>
                  <div className="text-xs text-slate-400">{a.detail}</div>
                </div>
                <span className="text-xs text-slate-400 shrink-0">{fmtDate(a.time)} {fmtTime(a.time)}</span>
              </div>
            ))}
          </div>
        )}
      </Card>
    </div>
  )
}
