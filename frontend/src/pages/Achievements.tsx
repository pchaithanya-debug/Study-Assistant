import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Trophy, Lock } from 'lucide-react'
import { api, errMsg, fmtDate } from '../lib/api'
import { Card, Badge, SkeletonCards } from '../components/ui/primitives'
import { useToast } from '../components/ui/Toast'

interface Achievement {
  id: number
  code: string
  title: string
  description: string
  icon: string
  xp_reward: number
  unlocked_at: string | null
}

const iconFallback: Record<string, string> = {
  first_quiz: '🎯', quiz_streak: '🔥', perfect_quiz: '💯', study_streak: '🔥',
  first_flashcard: '🃏', hundred_flashcards: '🃏', planner: '📅', document: '📄',
  tutor: '💬', xp: '⚡', learner: '🎓', night_owl: '🦉',
}

export default function Achievements() {
  const { toast } = useToast()
  const [achievements, setAchievements] = useState<Achievement[] | null>(null)

  useEffect(() => {
    api.get('/achievements').then((r) => setAchievements(r.data)).catch((e) => toast(errMsg(e), 'error'))
  }, [])

  if (!achievements) return <SkeletonCards count={4} />

  const unlocked = achievements.filter((a) => a.unlocked_at)
  const locked = achievements.filter((a) => !a.unlocked_at)

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold">Achievements</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
            {unlocked.length} of {achievements.length} unlocked
          </p>
        </div>
        <Badge color="amber"><Trophy className="h-3 w-3" /> {unlocked.length}/{achievements.length}</Badge>
      </div>

      {unlocked.length > 0 && (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {unlocked.map((a) => (
            <Card key={a.code} className="!p-4 border-emerald-200 dark:border-emerald-500/25">
              <div className="flex items-start gap-3">
                <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-xl bg-emerald-100 text-2xl dark:bg-emerald-500/15">
                  {a.icon || iconFallback[a.code] || '🏆'}
                </div>
                <div className="flex-1 min-w-0">
                  <div className="text-sm font-semibold">{a.title}</div>
                  <p className="text-xs text-slate-400 mt-0.5">{a.description}</p>
                  <div className="mt-2 flex items-center gap-2">
                    <Badge color="green">Unlocked {fmtDate(a.unlocked_at)}</Badge>
                    <Badge color="amber">+{a.xp_reward} XP</Badge>
                  </div>
                </div>
              </div>
            </Card>
          ))}
        </div>
      )}

      {locked.length > 0 && (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {locked.map((a) => (
            <Card key={a.code} className="!p-4 opacity-70">
              <div className="flex items-start gap-3">
                <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-xl bg-slate-100 text-slate-400 dark:bg-slate-800">
                  <Lock className="h-5 w-5" />
                </div>
                <div className="flex-1 min-w-0">
                  <div className="text-sm font-semibold text-slate-500 dark:text-slate-400">{a.title}</div>
                  <p className="text-xs text-slate-400 mt-0.5">{a.description}</p>
                  <Badge color="slate" className="mt-2">+{a.xp_reward} XP on unlock</Badge>
                </div>
              </div>
            </Card>
          ))}
        </div>
      )}

      <p className="text-xs text-slate-400">
        <Link to="/dashboard" className="text-brand-600 dark:text-brand-400 hover:underline">Back to dashboard</Link> · Achievements are checked and unlocked automatically as you study.
      </p>
    </div>
  )
}
